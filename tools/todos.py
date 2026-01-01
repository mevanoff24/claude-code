"""Todo list management tools."""

from typing import Dict, List, Optional
from ..core_types import ToolResult, Todo, TodoStatus


class TodoManager:
    """Manage todo items for tracking tasks."""
    
    def __init__(self):
        """Initialize todo manager."""
        self.todos: Dict[str, Todo] = {}
        self.next_id = 1
    
    def create(self, task: str, dependencies: Optional[List[str]] = None) -> ToolResult:
        """Create a new todo item.
        
        Args:
            task: Task description
            dependencies: List of task IDs this depends on
            
        Returns:
            ToolResult with created todo
        """
        try:
            todo_id = f"T{self.next_id}"
            self.next_id += 1
            
            todo = Todo(
                id=todo_id,
                task=task,
                status=TodoStatus.PENDING,
                dependencies=dependencies or []
            )
            
            self.todos[todo_id] = todo
            
            return ToolResult(
                success=True,
                output=f"Created todo {todo_id}: {task}",
                metadata={'todo_id': todo_id, 'todo': todo}
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to create todo: {str(e)}"
            )
    
    def update(self, task_id: str, status: str) -> ToolResult:
        """Update todo status.
        
        Args:
            task_id: Todo ID
            status: New status (pending, in_progress, completed, blocked)
            
        Returns:
            ToolResult indicating success
        """
        try:
            if task_id not in self.todos:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Todo not found: {task_id}"
                )
            
            # Validate status
            try:
                new_status = TodoStatus(status.lower())
            except ValueError:
                return ToolResult(
                    success=False,
                    output="",
                    error=f"Invalid status: {status}. Use: pending, in_progress, completed, blocked"
                )
            
            old_status = self.todos[task_id].status
            self.todos[task_id].status = new_status
            
            return ToolResult(
                success=True,
                output=f"Updated {task_id}: {old_status.value} → {new_status.value}",
                metadata={'task_id': task_id, 'old_status': old_status, 'new_status': new_status}
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to update todo: {str(e)}"
            )
    
    def list_todos(self, status_filter: Optional[str] = None) -> ToolResult:
        """List all todos.
        
        Args:
            status_filter: Optional status to filter by
            
        Returns:
            ToolResult with todo list
        """
        try:
            todos = list(self.todos.values())
            
            # Filter by status if requested
            if status_filter:
                try:
                    filter_status = TodoStatus(status_filter.lower())
                    todos = [t for t in todos if t.status == filter_status]
                except ValueError:
                    return ToolResult(
                        success=False,
                        output="",
                        error=f"Invalid status filter: {status_filter}"
                    )
            
            if not todos:
                msg = "No todos found"
                if status_filter:
                    msg += f" with status '{status_filter}'"
                return ToolResult(success=True, output=msg)
            
            # Format output
            output_lines = []
            for todo in todos:
                status_icon = {
                    TodoStatus.PENDING: '⏳',
                    TodoStatus.IN_PROGRESS: '▶️',
                    TodoStatus.COMPLETED: '✓',
                    TodoStatus.BLOCKED: '🚫'
                }.get(todo.status, '?')
                
                line = f"{status_icon} {todo.id}: {todo.task} [{todo.status.value}]"
                if todo.dependencies:
                    line += f" (depends on: {', '.join(todo.dependencies)})"
                output_lines.append(line)
            
            return ToolResult(
                success=True,
                output='\n'.join(output_lines),
                metadata={'count': len(todos), 'todos': todos}
            )
            
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to list todos: {str(e)}"
            )
    
    def get_next_todo(self) -> Optional[Todo]:
        """Get the next pending todo that has no pending dependencies.
        
        Returns:
            Next todo to work on, or None
        """
        for todo in self.todos.values():
            if todo.status != TodoStatus.PENDING:
                continue
            
            # Check if all dependencies are completed
            if todo.dependencies:
                deps_completed = all(
                    self.todos.get(dep_id, Todo(id="", task="", status=TodoStatus.COMPLETED)).status == TodoStatus.COMPLETED
                    for dep_id in todo.dependencies
                )
                if not deps_completed:
                    continue
            
            return todo
        
        return None


# Global todo manager instance
_todo_manager = TodoManager()


def todo_create(task: str, dependencies: Optional[List[str]] = None) -> ToolResult:
    """Create a new todo item."""
    return _todo_manager.create(task, dependencies)


def todo_update(task_id: str, status: str) -> ToolResult:
    """Update a todo item's status."""
    return _todo_manager.update(task_id, status)


def todo_list(status_filter: Optional[str] = None) -> ToolResult:
    """List all todo items."""
    return _todo_manager.list_todos(status_filter)


def get_todo_manager() -> TodoManager:
    """Get the global todo manager instance."""
    return _todo_manager
