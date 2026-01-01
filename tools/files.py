"""File reading and writing tools."""

from pathlib import Path
from typing import Optional
from ..core_types import ToolResult


class FileTools:
    """File operation tools."""
    
    def __init__(self, workspace_dir: str = "/tmp/claude_code_workspace"):
        """Initialize file tools.
        
        Args:
            workspace_dir: Root directory for file operations
        """
        self.workspace_dir = Path(workspace_dir)
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        
        # Maximum file size to read (10MB)
        self.max_file_size = 10 * 1024 * 1024
    
    def _resolve_path(self, path: str) -> Path:
        """Resolve and validate a path within workspace.
        
        Args:
            path: Relative or absolute path
            
        Returns:
            Resolved absolute path
            
        Raises:
            ValueError: If path is outside workspace
        """
        # Handle absolute paths by making them relative
        if Path(path).is_absolute():
            path = str(Path(path).relative_to('/'))
        
        full_path = (self.workspace_dir / path).resolve()
        
        # Ensure path is within workspace (prevent directory traversal)
        try:
            full_path.relative_to(self.workspace_dir.resolve())
        except ValueError:
            raise ValueError(f"Path outside workspace: {path}")
        
        return full_path
    
    def read_file(self, path: str) -> ToolResult:
        """Read contents of a file.
        
        Args:
            path: Path to file (relative to workspace)
            
        Returns:
            ToolResult with file contents
        """
        try:
            file_path = self._resolve_path(path)
            
            if not file_path.exists():
                return ToolResult(
                    success=False,
                    output="",
                    error=f"File not found: {path}"
                )
            
            if not file_path.is_file():
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Path is not a file: {path}"
                )
            
            # Check file size
            file_size = file_path.stat().st_size
            if file_size > self.max_file_size:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"File too large: {file_size} bytes (max: {self.max_file_size})"
                )
            
            # Read file
            content = file_path.read_text(encoding='utf-8')
            
            return ToolResult(
                success=True,
                output=content,
                metadata={
                    'path': path,
                    'size': file_size,
                    'lines': len(content.split('\n'))
                }
            )
            
        except UnicodeDecodeError:
            return ToolResult(
                success=False,
                output="",
                error=f"File is not valid UTF-8 text: {path}"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Read error: {str(e)}"
            )
    
    def write_file(self, path: str, content: str, create_dirs: bool = True) -> ToolResult:
        """Write content to a file.
        
        Args:
            path: Path to file (relative to workspace)
            content: Content to write
            create_dirs: Create parent directories if needed
            
        Returns:
            ToolResult indicating success
        """
        try:
            file_path = self._resolve_path(path)
            
            # Create parent directories if needed
            if create_dirs:
                file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Check if we're overwriting
            overwriting = file_path.exists()
            
            # Write file
            file_path.write_text(content, encoding='utf-8')
            
            action = "Updated" if overwriting else "Created"
            size = len(content.encode('utf-8'))
            
            return ToolResult(
                success=True,
                output=f"{action} file: {path} ({size} bytes)",
                metadata={
                    'path': path,
                    'size': size,
                    'lines': len(content.split('\n')),
                    'overwritten': overwriting
                }
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Write error: {str(e)}"
            )
    
    def list_files(self, path: str = ".", recursive: bool = False) -> ToolResult:
        """List files in a directory.
        
        Args:
            path: Directory path (relative to workspace)
            recursive: List recursively
            
        Returns:
            ToolResult with file listing
        """
        try:
            dir_path = self._resolve_path(path)
            
            if not dir_path.exists():
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Directory not found: {path}"
                )
            
            if not dir_path.is_dir():
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Path is not a directory: {path}"
                )
            
            # List files
            files = []
            if recursive:
                for item in dir_path.rglob('*'):
                    if item.is_file():
                        rel_path = item.relative_to(dir_path)
                        files.append(str(rel_path))
            else:
                for item in dir_path.iterdir():
                    files.append(item.name + ('/' if item.is_dir() else ''))
            
            files.sort()
            output = '\n'.join(files) if files else "(empty directory)"
            
            return ToolResult(
                success=True,
                output=output,
                metadata={'path': path, 'count': len(files)}
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"List error: {str(e)}"
            )


def read_file(path: str, workspace_dir: str = "/tmp/claude_code_workspace") -> ToolResult:
    """Read a file."""
    tool = FileTools(workspace_dir=workspace_dir)
    return tool.read_file(path)


def write_file(path: str, content: str, workspace_dir: str = "/tmp/claude_code_workspace") -> ToolResult:
    """Write a file."""
    tool = FileTools(workspace_dir=workspace_dir)
    return tool.write_file(path, content)


def list_files(path: str = ".", workspace_dir: str = "/tmp/claude_code_workspace", recursive: bool = False) -> ToolResult:
    """List files in directory."""
    tool = FileTools(workspace_dir=workspace_dir)
    return tool.list_files(path, recursive=recursive)
