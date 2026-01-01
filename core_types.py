"""Core data structures for Claude Code."""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class ToolName(str, Enum):
    """Available tools."""
    BASH = "bash"
    GREP = "grep"
    READ_FILE = "read_file"
    WRITE_FILE = "write_file"
    WEB_SEARCH = "web_search"
    TODO_CREATE = "todo_create"
    TODO_UPDATE = "todo_update"
    TODO_LIST = "todo_list"
    MCP_TOOL = "mcp_tool"  # MCP tool execution


class TodoStatus(str, Enum):
    """Todo item statuses."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


@dataclass
class ToolResult:
    """Result from a tool execution."""
    success: bool
    output: str
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __str__(self) -> str:
        if self.success:
            return f"✓ {self.output}"
        else:
            return f"✗ {self.error or self.output}"


@dataclass
class Todo:
    """A todo item in the plan."""
    id: str
    task: str
    status: TodoStatus = TodoStatus.PENDING
    dependencies: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PlanStep:
    """A step in the execution plan."""
    id: int
    description: str
    tool: Optional[ToolName] = None
    arguments: Dict[str, Any] = field(default_factory=dict)
    completed: bool = False
    result: Optional[ToolResult] = None