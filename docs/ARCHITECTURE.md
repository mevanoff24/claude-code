# Claude Code - Architecture Documentation

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                           USER REQUEST                               │
│                   "create a python web server"                       │
└────────────────────────────────┬────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         ORCHESTRATOR                                 │
│  (orchestrator.py)                                                   │
│  - Main control loop                                                 │
│  - Coordinates agents                                                │
│  - Manages execution flow                                            │
└─────────────────┬───────────────────────────┬────────────────────────┘
                  │                           │
                  │ create_plan()             │ execute_step()
                  ▼                           ▼
┌──────────────────────────┐    ┌─────────────────────────────────────┐
│   PLANNING AGENT         │    │    EXECUTION AGENT                  │
│   (agents/planner.py)    │    │    (agents/executor.py)             │
│                          │    │                                     │
│  • Analyze request       │    │  • Execute tool calls               │
│  • Break into steps      │    │  • Interpret results                │
│  • Select tools          │    │  • Handle errors                    │
│  • Create PlanSteps      │    │  • Suggest next actions             │
│  • Reflect on results    │    │  • Stream output                    │
└──────────┬───────────────┘    └─────────────┬───────────────────────┘
           │                                  │
           │ Plan: List[PlanStep]             │ call_tool()
           │                                  ▼
           │                    ┌─────────────────────────────────────┐
           │                    │        TOOL REGISTRY                │
           │                    │   (agents/executor.py)              │
           │                    │                                     │
           │                    │   ToolName → Tool Function          │
           │                    └─────────────┬───────────────────────┘
           │                                  │
           └──────────────────────────────────┼────────────────────────┐
                                             │                        │
              ┌──────────────────────────────┼─────────────┐          │
              │                              │             │          │
              ▼                              ▼             ▼          ▼
    ┌──────────────────┐        ┌──────────────────┐  ┌────────┐  ┌─────┐
    │   BASH TOOL      │        │   FILE TOOLS     │  │  GREP  │  │ ... │
    │  (tools/bash.py) │        │ (tools/files.py) │  │  TOOL  │  │     │
    │                  │        │                  │  │        │  │     │
    │ • Execute cmds   │        │ • read_file()    │  │ Search │  │Web  │
    │ • Safety checks  │        │ • write_file()   │  │ files  │  │Todo │
    │ • Timeout        │        │ • list_files()   │  │ Regex  │  │etc. │
    │ • Capture output │        │ • Path validate  │  │ match  │  │     │
    └──────────────────┘        └──────────────────┘  └────────┘  └─────┘
              │                              │             │          │
              └──────────────────────────────┼─────────────┘          │
                                             │                        │
                                             ▼                        │
                                    ┌──────────────────┐              │
                                    │  TOOL RESULT     │              │
                                    │ (core_types.py)  │              │
                                    │                  │              │
                                    │ • success: bool  │              │
                                    │ • output: str    │              │
                                    │ • error: str     │              │
                                    │ • metadata: dict │              │
                                    └────────┬─────────┘              │
                                             │                        │
                                             └────────────────────────┘
                                             │
                                             ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         TERMINAL UI                                  │
│  (ui/terminal.py)                                                    │
│                                                                      │
│  • Stream output                                                     │
│  • Show progress bars                                                │
│  • Display step results                                              │
│  • Format errors                                                     │
│  • User prompts                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

## Control Flow: Plan → Act → Observe → Reflect

```
1. PLAN
   ┌──────────────────────────────────────┐
   │ PlanningAgent.create_plan()          │
   │                                      │
   │ Input: User request + context        │
   │ Output: List[PlanStep]               │
   │                                      │
   │ Example:                             │
   │  Step 1: List files (bash)           │
   │  Step 2: Read main.py (read_file)    │
   │  Step 3: Create test.py (write_file) │
   └──────────────────────────────────────┘
            │
            ▼
2. ACT
   ┌──────────────────────────────────────┐
   │ ExecutionAgent.execute_step()        │
   │                                      │
   │ For each step:                       │
   │  - Call appropriate tool             │
   │  - Pass arguments                    │
   │  - Capture result                    │
   └──────────────────────────────────────┘
            │
            ▼
3. OBSERVE
   ┌──────────────────────────────────────┐
   │ ExecutionAgent.interpret_result()    │
   │                                      │
   │ Analyze:                             │
   │  - Did it succeed?                   │
   │  - What did we learn?                │
   │  - Any errors?                       │
   │  - Need adjustments?                 │
   └──────────────────────────────────────┘
            │
            ▼
4. REFLECT
   ┌──────────────────────────────────────┐
   │ PlanningAgent.reflect_on_result()    │
   │                                      │
   │ Decide:                              │
   │  - Continue to next step?            │
   │  - Add more steps?                   │
   │  - Retry with different approach?    │
   │  - Ask for help?                     │
   └──────────────────────────────────────┘
            │
            └──────► Repeat until complete
```

## Data Structures

### PlanStep
```python
@dataclass
class PlanStep:
    id: int                          # Unique step identifier
    description: str                 # What this step does
    tool: Optional[ToolName]         # Which tool to use
    arguments: Dict[str, Any]        # Tool arguments
    completed: bool = False          # Execution status
    result: Optional[ToolResult]     # Execution result
```

### ToolResult
```python
@dataclass
class ToolResult:
    success: bool                    # Did it succeed?
    output: str                      # Tool output
    error: Optional[str]             # Error message if failed
    metadata: Dict[str, Any]         # Additional data
```

### Todo
```python
@dataclass
class Todo:
    id: str                          # Todo ID (T1, T2, ...)
    task: str                        # Task description
    status: TodoStatus               # pending/in_progress/completed/blocked
    dependencies: List[str]          # Dependent todo IDs
    metadata: Dict[str, Any]         # Extra info
```

## Component Details

### 1. Orchestrator (orchestrator.py)

**Responsibilities:**
- Accept user requests
- Coordinate planning and execution
- Manage iteration limits
- Handle errors and recovery
- Stream UI updates

**Key Methods:**
```python
run(user_request: str) -> bool
    # Execute a single request
    
interactive_mode()
    # Run in interactive mode
```

### 2. Planning Agent (agents/planner.py)

**Responsibilities:**
- Break down requests into steps
- Select appropriate tools
- Create execution plan
- Reflect on results
- Adjust plan as needed

**Key Methods:**
```python
create_plan(user_request: str) -> List[PlanStep]
    # Create execution plan
    
reflect_on_result(step: PlanStep, result: ToolResult) -> List[PlanStep]
    # Analyze result and potentially add steps
    
get_next_step() -> Optional[PlanStep]
    # Get next uncompleted step
```

**Current Implementation:**
- Uses heuristic-based planning
- Pattern matching on keywords
- Simple intent detection
- Can be replaced with LLM-based planning

### 3. Execution Agent (agents/executor.py)

**Responsibilities:**
- Execute plan steps
- Call tools with arguments
- Interpret results
- Handle errors
- Suggest next actions

**Key Methods:**
```python
execute_step(step: PlanStep) -> ToolResult
    # Execute a single step
    
interpret_result(step: PlanStep, result: ToolResult) -> str
    # Provide human-readable interpretation
    
suggest_next_action(step: PlanStep, result: ToolResult) -> str
    # Suggest what to do next
```

### 4. Tool Layer (tools/)

**Available Tools:**

#### Bash (tools/bash.py)
- Execute shell commands
- Safety: Blocks dangerous commands
- Timeout: 30 seconds default
- Captures stdout/stderr

```python
bash("ls -la") -> ToolResult
bash("python script.py") -> ToolResult
```

#### Grep (tools/grep.py)
- Pattern search in files
- Regex support
- Recursive search
- Line numbers

```python
grep(r"def \w+", ".") -> ToolResult
grep("TODO", "src/") -> ToolResult
```

#### Files (tools/files.py)
- Read/write files
- List directories
- Path validation
- Size limits (10MB)

```python
read_file("app.py") -> ToolResult
write_file("output.txt", "content") -> ToolResult
list_files(".", recursive=True) -> ToolResult
```

#### Web Search (tools/web.py)
- Mock implementation
- Returns sample results
- Ready for API integration

```python
web_search("python asyncio") -> ToolResult
```

#### Todos (tools/todos.py)
- Create/update todos
- Status tracking
- Dependency management
- List todos

```python
todo_create("Implement feature") -> ToolResult
todo_update("T1", "completed") -> ToolResult
todo_list() -> ToolResult
```

### 5. UI Layer (ui/terminal.py)

**Components:**

#### TerminalUI
- Print headers and sections
- Show step progress
- Display results
- Format errors
- User prompts

```python
ui.print_step_start(step)
ui.print_step_result(step, result, interpretation)
ui.print_completion(success, message)
```

#### ProgressIndicator
- Progress bars
- Percentage display
- Step counting

```python
progress = ProgressIndicator(total=10)
progress.update(1)  # Increment
```

## Safety & Security

### Sandboxing
- All operations in dedicated workspace
- Path traversal prevention
- File size limits
- Timeout protection

### Blocked Operations
```python
BLOCKED_COMMANDS = {
    'rm -rf /',
    'dd if=/dev/zero',
    'mkfs',
    'fdisk',
    ':(){ :|:& };:',  # Fork bomb
}
```

### Validation
- Command safety checks
- Path resolution and validation
- File size verification
- Timeout enforcement

## Extension Points

### Adding a New Tool

1. **Create tool file** (`tools/my_tool.py`):
```python
from ..core_types import ToolResult

def my_tool(arg: str) -> ToolResult:
    try:
        # Tool logic here
        result = process(arg)
        return ToolResult(success=True, output=result)
    except Exception as e:
        return ToolResult(success=False, output="", error=str(e))
```

2. **Add to ToolName enum** (`core_types.py`):
```python
class ToolName(str, Enum):
    MY_TOOL = "my_tool"
```

3. **Register in executor** (`agents/executor.py`):
```python
self.tool_registry[ToolName.MY_TOOL] = lambda args: my_tool(args['arg'])
```

### Integrating Real LLM

Replace planning in `agents/planner.py`:

```python
import anthropic
import json

def create_plan(self, user_request: str) -> List[PlanStep]:
    client = anthropic.Anthropic()
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        messages=[{
            "role": "user",
            "content": f"{PLANNER_SYSTEM_PROMPT}\n\nTask: {user_request}"
        }]
    )
    
    # Parse JSON response
    plan_data = json.loads(response.content[0].text)
    
    # Convert to PlanStep objects
    plan = []
    for i, step_data in enumerate(plan_data, 1):
        plan.append(PlanStep(
            id=i,
            description=step_data['description'],
            tool=ToolName(step_data['tool']),
            arguments=step_data['arguments']
        ))
    
    return plan
```

## Performance Characteristics

**Tool Execution Times:**
- Bash: 50-200ms (command dependent)
- File read: 5-20ms (small files)
- File write: 10-30ms
- Grep: 20-100ms (directory size dependent)
- Todo operations: <5ms

**Memory Usage:**
- Minimal: ~10-20MB base
- Scales with workspace size
- File size limits prevent OOM

**Scalability:**
- Single-threaded execution
- Sequential step processing
- Could be parallelized for independent steps

## Testing Strategy

### Unit Tests
```python
# Test individual tools
def test_bash_tool():
    result = bash("echo test")
    assert result.success
    assert "test" in result.output

def test_file_operations():
    write_file("test.txt", "content")
    result = read_file("test.txt")
    assert result.output == "content"
```

### Integration Tests
```python
# Test orchestrator
def test_orchestrator():
    assistant = ClaudeCode(workspace_dir="/tmp/test")
    success = assistant.run("create hello.py")
    assert success
```

### Safety Tests
```python
# Test safety features
def test_dangerous_command_blocked():
    result = bash("rm -rf /")
    assert not result.success
    assert "blocked" in result.error.lower()
```

## Future Enhancements

1. **LLM Integration**: Replace heuristic planning
2. **Multi-file Context**: Understand project structure
3. **Git Integration**: Version control operations
4. **Testing Tools**: pytest integration
5. **Database Tools**: SQL execution
6. **API Tools**: HTTP requests
7. **Code Analysis**: AST parsing, linting
8. **Web UI**: Flask/FastAPI frontend
9. **Conversation Memory**: Persistent state
10. **Error Recovery**: Intelligent retry logic

---

**Architecture designed for:**
- ✅ Modularity
- ✅ Extensibility  
- ✅ Safety
- ✅ Maintainability
- ✅ Testing
