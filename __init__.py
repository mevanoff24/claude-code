"""Claude Code - A simplified AI coding assistant.

This package implements a basic version of Claude Code with:
- Planning and execution agents
- Tool layer (bash, grep, file ops, web search, todos)
- Sandboxed execution environment
- Streaming terminal UI
"""

__version__ = '0.1.0'

from .orchestrator import ClaudeCode, main
from .agents import PlanningAgent, ExecutionAgent
from .core_types import ToolResult, PlanStep, Todo, TodoStatus
from .ui import TerminalUI

__all__ = [
    'ClaudeCode',
    'main',
    'PlanningAgent',
    'ExecutionAgent',
    'ToolResult',
    'PlanStep',
    'Todo',
    'TodoStatus',
    'TerminalUI',
]
