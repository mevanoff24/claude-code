"""Execution agent for running planned steps."""

from typing import Dict, Any, Callable, Optional
from ..core_types import PlanStep, ToolResult, ToolName
from ..tools import (
    bash, grep, read_file, write_file, list_files,
    web_search, todo_create, todo_update, todo_list
)
from ..prompts import EXECUTOR_SYSTEM_PROMPT


class ExecutionAgent:
    """Agent responsible for executing planned steps."""

    def __init__(self, workspace_dir: str = "/tmp/claude_code_workspace", mcp_manager=None):
        """Initialize execution agent.

        Args:
            workspace_dir: Workspace directory for tools
            mcp_manager: Optional MCP manager for MCP tool execution
        """
        self.workspace_dir = workspace_dir
        self.mcp_manager = mcp_manager

        # Map tool names to functions
        self.tool_registry: Dict[ToolName, Callable] = {
            ToolName.BASH: lambda args: bash(args['command'], workspace_dir=self.workspace_dir),
            ToolName.GREP: lambda args: grep(
                args['pattern'],
                args.get('path', '.'),
                workspace_dir=self.workspace_dir
            ),
            ToolName.READ_FILE: lambda args: read_file(args['path'], workspace_dir=self.workspace_dir),
            ToolName.WRITE_FILE: lambda args: write_file(
                args['path'],
                args['content'],
                workspace_dir=self.workspace_dir
            ),
            ToolName.WEB_SEARCH: lambda args: web_search(args['query']),
            ToolName.TODO_CREATE: lambda args: todo_create(args['task']),
            ToolName.TODO_UPDATE: lambda args: todo_update(args['task_id'], args['status']),
            ToolName.TODO_LIST: lambda args: todo_list(args.get('status_filter')),
        }

    def execute_step(self, step: PlanStep) -> ToolResult:
        """Execute a single plan step.

        Args:
            step: The step to execute

        Returns:
            ToolResult from execution
        """
        if step.tool is None:
            return ToolResult(
                success=False,
                output="",
                error="Step has no tool specified"
            )

        # Handle MCP tools separately
        if step.tool == ToolName.MCP_TOOL:
            return self._execute_mcp_tool(step)

        if step.tool not in self.tool_registry:
            return ToolResult(
                success=False,
                output="",
                error=f"Unknown tool: {step.tool}"
            )

        try:
            # Get the tool function
            tool_func = self.tool_registry[step.tool]

            # Execute the tool with arguments
            result = tool_func(step.arguments)

            return result

        except KeyError as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Missing required argument: {str(e)}"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Execution error: {str(e)}"
            )

    def interpret_result(self, step: PlanStep, result: ToolResult) -> str:
        """Interpret and summarize a step result.

        Args:
            step: The executed step
            result: The execution result

        Returns:
            Human-readable interpretation
        """
        # In a real implementation, this would use an LLM with EXECUTOR_SYSTEM_PROMPT
        # to provide intelligent interpretation

        if result.success:
            summary = f"✓ Step {step.id} completed: {step.description}\n"

            # Add specific insights based on tool
            if step.tool == ToolName.BASH:
                if result.output and result.output != "(no output)":
                    summary += f"Output:\n{result.output}"

            elif step.tool == ToolName.READ_FILE:
                lines = result.metadata.get('lines', 0)
                summary += f"File has {lines} lines"

            elif step.tool == ToolName.WRITE_FILE:
                summary += result.output

            elif step.tool == ToolName.GREP:
                matches = result.metadata.get('match_count', 0)
                summary += f"Found {matches} matches"

            else:
                if result.output:
                    # Truncate long output
                    output = result.output
                    if len(output) > 500:
                        output = output[:500] + "\n... (truncated)"
                    summary += f"\n{output}"

        else:
            summary = f"✗ Step {step.id} failed: {step.description}\n"
            summary += f"Error: {result.error}"

        return summary

    def suggest_next_action(self, step: PlanStep, result: ToolResult) -> str:
        """Suggest what to do next based on the result.

        Args:
            step: The executed step
            result: The execution result

        Returns:
            Suggestion for next action
        """
        if result.success:
            return "Continue to next step"

        # Provide suggestions for common failures
        if step.tool == ToolName.READ_FILE:
            if "not found" in result.error.lower():
                return "File doesn't exist. List directory to find available files."

        elif step.tool == ToolName.BASH:
            if result.metadata.get('return_code') == 127:
                return "Command not found. Check if the program is installed."
            elif result.metadata.get('return_code') == 126:
                return "Permission denied. Check file permissions."

        elif step.tool == ToolName.WRITE_FILE:
            if "permission" in result.error.lower():
                return "Permission denied. Check directory permissions."

        return "Review the error and adjust the plan"

    def _execute_mcp_tool(self, step: PlanStep) -> ToolResult:
        """Execute an MCP tool.

        Args:
            step: Plan step with MCP tool

        Returns:
            ToolResult from MCP execution
        """
        if not self.mcp_manager:
            return ToolResult(
                success=False,
                output="",
                error="MCP is not enabled. Set enable_mcp=True when creating ClaudeCode."
            )

        # Extract MCP tool name and arguments
        tool_name = step.arguments.get('tool_name')
        tool_args = step.arguments.get('arguments', {})

        if not tool_name:
            return ToolResult(
                success=False,
                output="",
                error="MCP tool name not specified in arguments"
            )

        # Execute MCP tool
        from ..tools.mcp_tool import MCPToolExecutor
        executor = MCPToolExecutor(self.mcp_manager)

        return executor.execute(tool_name, tool_args)