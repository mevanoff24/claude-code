"""Bash command execution tool."""

import subprocess
import shlex
from pathlib import Path
from typing import Optional
from ..core_types import ToolResult


class BashTool:
    """Execute bash commands in a sandboxed environment."""

    # Commands that are blocked for safety
    BLOCKED_COMMANDS = {
        'rm -rf /',
        'dd if=/dev/zero',
        'mkfs',
        'fdisk',
        ':(){ :|:& };:',  # Fork bomb
    }

    # Dangerous command patterns
    DANGEROUS_PATTERNS = [
        'rm -rf',
        'chmod -R 777',
        '> /dev/sda',
    ]

    def __init__(self, workspace_dir: str = "/tmp/claude_code_workspace", timeout: int = 30):
        """Initialize bash tool.

        Args:
            workspace_dir: Working directory for command execution
            timeout: Maximum execution time in seconds
        """
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        self.timeout = timeout

    def _is_safe_command(self, command: str) -> tuple[bool, Optional[str]]:
        """Check if a command is safe to execute.

        Returns:
            (is_safe, reason_if_unsafe)
        """
        # Check exact matches
        if command.strip() in self.BLOCKED_COMMANDS:
            return False, f"Blocked command: {command}"

        # Check dangerous patterns
        for pattern in self.DANGEROUS_PATTERNS:
            if pattern in command:
                return False, f"Dangerous pattern detected: {pattern}"

        # Additional checks
        if command.strip().startswith('sudo'):
            return False, "sudo commands are not allowed"

        return True, None

    def execute(self, command: str) -> ToolResult:
        """Execute a bash command.

        Args:
            command: Shell command to execute

        Returns:
            ToolResult with command output
        """
        # Safety check
        is_safe, reason = self._is_safe_command(command)
        if not is_safe:
            return ToolResult(
                success=False,
                output="",
                error=f"Command blocked for safety: {reason}"
            )

        try:
            # Execute command
            result = subprocess.run(
                command,
                shell=True,
                cwd=str(self.workspace_dir),
                capture_output=True,
                text=True,
                timeout=self.timeout,
                env={'PATH': '/usr/local/bin:/usr/bin:/bin'}
            )

            # Prepare output
            output = result.stdout
            error_msg = None

            if result.stderr:
                output += f"\nSTDERR:\n{result.stderr}"

                # Check for common interactive script issues
                if "EOFError" in result.stderr and "input" in result.stderr:
                    error_msg = "Script requires user input but runs non-interactively. Remove input() calls and use hardcoded values or sys.argv instead."
                elif "EOFError" in result.stderr:
                    error_msg = "Script tried to read input in non-interactive mode. Scripts should not use input()."

            success = result.returncode == 0

            if not success and not error_msg:
                error_msg = f"Command failed with exit code {result.returncode}"

            return ToolResult(
                success=success,
                output=output.strip() if output else "(no output)",
                error=error_msg,
                metadata={
                    'return_code': result.returncode,
                    'command': command
                }
            )

        except subprocess.TimeoutExpired:
            return ToolResult(
                success=False,
                output="",
                error=f"Command timed out after {self.timeout} seconds",
                metadata={'command': command}
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Execution error: {str(e)}",
                metadata={'command': command}
            )


def bash(command: str, workspace_dir: str = "/tmp/claude_code_workspace") -> ToolResult:
    """Execute a bash command.

    Args:
        command: Shell command to execute
        workspace_dir: Working directory

    Returns:
        ToolResult with output
    """
    tool = BashTool(workspace_dir=workspace_dir)
    return tool.execute(command)