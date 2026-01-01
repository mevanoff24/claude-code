"""Grep pattern search tool."""

import re
import subprocess
from pathlib import Path
from typing import List, Optional
from ..core_types import ToolResult


class GrepTool:
    """Search for patterns in files."""
    
    def __init__(self, workspace_dir: str = "/tmp/claude_code_workspace"):
        """Initialize grep tool.
        
        Args:
            workspace_dir: Root directory for searches
        """
        self.workspace_dir = Path(workspace_dir)
    
    def execute(
        self,
        pattern: str,
        path: str = ".",
        recursive: bool = True,
        case_sensitive: bool = False,
        show_line_numbers: bool = True
    ) -> ToolResult:
        """Search for a pattern in files.
        
        Args:
            pattern: Regex pattern to search for
            path: File or directory path (relative to workspace)
            recursive: Search recursively in directories
            case_sensitive: Case-sensitive search
            show_line_numbers: Include line numbers in output
            
        Returns:
            ToolResult with matching lines
        """
        try:
            # Build search path
            search_path = self.workspace_dir / path
            
            # Validate path
            if not search_path.exists():
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Path not found: {path}"
                )
            
            # Build grep command
            cmd = ['grep']
            
            if not case_sensitive:
                cmd.append('-i')
            
            if show_line_numbers:
                cmd.append('-n')
            
            if recursive and search_path.is_dir():
                cmd.extend(['-r', '--exclude-dir=.git', '--exclude-dir=node_modules'])
            
            cmd.extend(['-E', pattern, str(search_path)])
            
            # Execute grep
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            # grep returns 1 when no matches found, which is not an error
            if result.returncode > 1:
                return ToolResult(
                    success=False,
                    output=result.stdout,
                    error=f"Grep failed: {result.stderr}"
                )
            
            matches = result.stdout.strip()
            
            if not matches:
                return ToolResult(
                    success=True,
                    output="No matches found",
                    metadata={'pattern': pattern, 'match_count': 0}
                )
            
            # Count matches
            match_count = len(matches.split('\n'))
            
            return ToolResult(
                success=True,
                output=matches,
                metadata={
                    'pattern': pattern,
                    'match_count': match_count,
                    'path': path
                }
            )
            
        except subprocess.TimeoutExpired:
            return ToolResult(
                success=False,
                output="",
                error="Grep search timed out"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Search error: {str(e)}"
            )


def grep(
    pattern: str,
    path: str = ".",
    workspace_dir: str = "/tmp/claude_code_workspace",
    **kwargs
) -> ToolResult:
    """Search for a pattern in files.
    
    Args:
        pattern: Regex pattern to search for
        path: File or directory path
        workspace_dir: Root directory
        **kwargs: Additional options (recursive, case_sensitive, etc.)
        
    Returns:
        ToolResult with matches
    """
    tool = GrepTool(workspace_dir=workspace_dir)
    return tool.execute(pattern, path, **kwargs)
