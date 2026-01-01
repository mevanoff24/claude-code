# Claude Code - AI Coding Assistant

A working Python implementation of a simplified version of Claude Code, demonstrating how an AI coding assistant works with planning, tool execution, and streaming interfaces.

## Features

- **🤖 Dual-Agent Architecture**: Separate planning and execution agents
- **🛠️ Rich Tool Layer**: Bash, grep, file operations, web search, todo management
- **🎯 Agent Skills System**: Domain-specific knowledge (Python, Data Analysis, Testing, Debugging)
- **🔒 Sandboxed Execution**: Safe command execution with timeouts and restrictions
- **📊 Streaming UI**: Real-time terminal output with progress tracking
- **🔄 Reflective Loop**: Plan → Act → Observe → Reflect pattern
- **📝 Todo Management**: Track complex multi-step tasks

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    User Request                          │
└─────────────────┬───────────────────────────────────────┘
                  │
                  ▼
          ┌───────────────┐
          │ PlanningAgent │ ◄── Creates execution plan
          └───────┬───────┘
                  │
                  ▼
          ┌───────────────┐
          │ExecutionAgent │ ◄── Executes each step
          └───────┬───────┘
                  │
                  ▼
          ┌───────────────┐
          │  Tool Layer   │ ◄── bash, grep, files, web, todos
          └───────┬───────┘
                  │
                  ▼
          ┌───────────────┐
          │  Reflection   │ ◄── Adjust plan based on results
          └───────────────┘
```

## Installation

```bash
# Clone or copy the code
cd claude_code

# No dependencies required! Uses only Python standard library
# (Optional: install dependencies for production features)
pip install -r requirements.txt
```

## Usage

### Interactive Mode

```bash
python main.py
```

This starts an interactive session where you can enter multiple requests:

```
Claude Code - Interactive Mode
Enter your coding requests (type 'exit' to quit)

────────────────────────────────────────────────────────────
Request: create a hello world python script

============================================================
  Claude Code: create a hello world python script
============================================================

ℹ️  Creating execution plan...

Current Plan:

○ Step 1: List files in workspace to understand current state
   Tool: bash
○ Step 2: Create hello.py
   Tool: write_file

Progress: 0/2 steps completed

▶ Step 1: List files in workspace to understand current state
  Tool: bash
  Args: {'command': 'ls -la'}

✓ Success
...
```

### Single Request Mode

```bash
# Execute a single request
python main.py create a python script that prints hello world

# With custom workspace
python main.py --workspace ~/my_project "list all python files"

# Quiet mode
python main.py --quiet "read main.py"
```

## Available Tools

### Bash Execution
```python
bash("ls -la")
bash("python script.py")
bash("cat file.txt")
```

### Pattern Search
```python
grep("def.*main", ".")  # Search for 'def.*main' pattern
grep("TODO", "src/")    # Find TODOs in src directory
```

### File Operations
```python
read_file("script.py")
write_file("output.txt", "content")
list_files(".", recursive=True)
```

### Web Search (Mock)
```python
web_search("python async programming")
```

### Todo Management
```python
todo_create("Implement feature X")
todo_update("T1", "completed")
todo_list()
```

## Project Structure

```
claude_code/
├── main.py              # Entry point
├── orchestrator.py      # Main control loop
├── types.py            # Data structures
├── prompts.py          # System prompts
├── agents/
│   ├── planner.py      # Planning agent
│   └── executor.py     # Execution agent
├── tools/
│   ├── bash.py         # Bash execution
│   ├── grep.py         # Pattern search
│   ├── files.py        # File operations
│   ├── web.py          # Web search
│   └── todos.py        # Todo management
└── ui/
    └── terminal.py     # Terminal interface
```

## Example Execution Flow

```python
from claude_code import ClaudeCode

# Initialize
assistant = ClaudeCode(workspace_dir="/tmp/my_workspace")

# Execute a request
success = assistant.run("create a python script that calculates fibonacci numbers")

# Interactive mode
assistant.interactive_mode()
```

## Safety Features

### Sandboxed Execution
- Commands run in isolated workspace directory
- Timeout protection (30 seconds default)
- Blocked dangerous commands (rm -rf /, fork bombs, etc.)
- No sudo access

### File System Protection
- Path traversal prevention
- File size limits (10MB max)
- Workspace isolation

## Extending the System

### Adding New Tools

```python
# In tools/custom.py
from ..types import ToolResult

def my_tool(arg1: str, arg2: int) -> ToolResult:
    try:
        # Tool implementation
        result = do_something(arg1, arg2)
        return ToolResult(
            success=True,
            output=result,
            metadata={'arg1': arg1, 'arg2': arg2}
        )
    except Exception as e:
        return ToolResult(
            success=False,
            output="",
            error=str(e)
        )

# Register in executor.py
self.tool_registry[ToolName.MY_TOOL] = lambda args: my_tool(args['arg1'], args['arg2'])
```

### Integrating Real LLM

Replace the heuristic planning in `agents/planner.py` with real LLM calls:

```python
import anthropic

def create_plan(self, user_request: str) -> List[PlanStep]:
    client = anthropic.Anthropic()
    
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        messages=[{
            "role": "user",
            "content": f"{PLANNER_SYSTEM_PROMPT}\n\nTask: {user_request}"
        }]
    )
    
    # Parse response into PlanStep objects
    plan_json = json.loads(response.content[0].text)
    return [PlanStep(**step) for step in plan_json]
```

## Comparison to Production Claude Code

### What This Implementation Has:
- ✅ Tool execution layer
- ✅ Sandboxed environment
- ✅ Planning and execution separation
- ✅ Streaming UI
- ✅ Reflection loop
- ✅ Todo management

### What Production Claude Code Adds:
- 🔹 Advanced LLM-based planning and reflection
- 🔹 Multi-file editing with intelligent context
- 🔹 Git integration and version control
- 🔹 Testing and validation
- 🔹 IDE integration
- 🔹 Advanced code understanding and generation
- 🔹 Error recovery and retry logic
- 🔹 Conversation history and context management

## Development

### Running Tests

```bash
# Test individual tools
python -c "from claude_code.tools import bash; print(bash('echo hello'))"

# Test the orchestrator
python main.py --workspace /tmp/test "create a test file"
```

### Adding Verbosity

```python
# Enable verbose output
assistant = ClaudeCode(verbose=True)

# Or from command line
python main.py --verbose "your request"
```

## Limitations

1. **Planning**: Uses heuristic planning instead of LLM-based planning
2. **Web Search**: Mock implementation - needs real API integration
3. **Error Recovery**: Basic retry logic - production needs sophisticated handling
4. **Context**: No conversation history across sessions
5. **Code Generation**: No AI-powered code writing - needs LLM integration

## Production Roadmap

To make this production-ready:

1. **Integrate Claude API** for intelligent planning and reflection
2. **Add Real Web Search** (Google, Bing, SerpAPI)
3. **Implement Persistent State** (SQLite for conversation history)
4. **Add Web UI** (Flask/FastAPI with SSE)
5. **Enhanced Error Recovery** with LLM-based debugging
6. **Git Integration** for version control
7. **Testing Framework** with validation tools
8. **Security Hardening** with additional sandboxing

## License

MIT License - Educational implementation for learning purposes.

## Credits

Inspired by Anthropic's Claude Code. This is an independent educational implementation demonstrating AI coding assistant patterns.
