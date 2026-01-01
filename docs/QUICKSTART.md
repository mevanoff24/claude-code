# Claude Code - Quick Start Guide

## 🚀 Quick Start (30 seconds)

```bash
# Navigate to the project
cd claude_code

# Run in interactive mode
PYTHONPATH=.. python main.py

# Or run a single command
PYTHONPATH=.. python main.py "create a hello world python script"
```

## 📦 What You Get

This is a **complete, working implementation** of a simplified Claude Code with:

- ✅ **Planning Agent**: Breaks down tasks into steps
- ✅ **Execution Agent**: Runs each step with proper error handling
- ✅ **8 Tools**: bash, grep, read/write files, web search, todos
- ✅ **Safety**: Sandboxed execution, timeouts, path validation
- ✅ **Streaming UI**: Real-time terminal output
- ✅ **Zero Dependencies**: Uses only Python standard library

## 🎯 Example Usage

### Interactive Mode
```bash
PYTHONPATH=.. python main.py

Request: create a python script that prints fibonacci numbers
Request: search for TODO comments in all files
Request: list all python files
Request: exit
```

### Single Command
```bash
# Create a file
PYTHONPATH=.. python main.py "create a hello world script"

# Read a file
PYTHONPATH=.. python main.py "read the main.py file"

# Run code
PYTHONPATH=.. python main.py "run the test script"

# With custom workspace
PYTHONPATH=.. python main.py --workspace ~/projects "list all files"
```

### Using the Python API
```python
import sys
sys.path.insert(0, '..')

from claude_code import ClaudeCode

# Create assistant
assistant = ClaudeCode(workspace_dir="/tmp/my_project")

# Execute a request
assistant.run("create a python web server")

# Interactive mode
assistant.interactive_mode()
```

### Using Tools Directly
```python
import sys
sys.path.insert(0, '..')

from claude_code.tools import bash, read_file, write_file, grep

# Write code
write_file("app.py", "print('Hello!')", workspace_dir="/tmp/demo")

# Execute it
result = bash("python app.py", workspace_dir="/tmp/demo")
print(result.output)  # "Hello!"

# Search for patterns
matches = grep(r"def \w+", ".", workspace_dir="/tmp/demo")
```

## 🎬 Run the Demo

```bash
# Full interactive demo of all features
PYTHONPATH=.. python demo.py
```

This will demonstrate:
1. Basic tool usage
2. Error handling and safety
3. Todo management
4. Pattern searching
5. Bash commands
6. Full orchestrator

## 📁 Project Structure

```
claude_code/
├── main.py              # Entry point - run this!
├── demo.py              # Comprehensive demo
├── orchestrator.py      # Main control loop
├── core_types.py        # Data structures
├── prompts.py          # System prompts
│
├── agents/
│   ├── planner.py      # Creates execution plans
│   └── executor.py     # Executes plans
│
├── tools/
│   ├── bash.py         # Shell command execution
│   ├── grep.py         # Pattern search
│   ├── files.py        # Read/write files
│   ├── web.py          # Web search (mock)
│   └── todos.py        # Todo management
│
└── ui/
    └── terminal.py     # Terminal streaming interface
```

## 🔧 Available Tools

### Bash
```python
bash("ls -la")
bash("python script.py")
bash("cat file.txt | grep pattern")
```

### File Operations
```python
read_file("app.py")
write_file("output.txt", "content")
list_files(".", recursive=True)
```

### Pattern Search
```python
grep(r"def \w+", ".")        # Find functions
grep("TODO", "src/")         # Find TODOs
grep("error", "logs.txt")    # Search in file
```

### Todo Management
```python
todo_create("Fix bug")
todo_update("T1", "completed")
todo_list()
```

### Web Search (Mock)
```python
web_search("python asyncio")
```

## ⚙️ Command Line Options

```bash
python main.py [OPTIONS] [REQUEST]

Options:
  --workspace DIR          Workspace directory (default: /tmp/claude_code_workspace)
  --max-iterations N       Max execution steps (default: 20)
  --quiet                  Reduce output verbosity
  -h, --help              Show help

Examples:
  python main.py                                    # Interactive mode
  python main.py "create test.py"                   # Single request
  python main.py --workspace ~/project "list files" # Custom workspace
  python main.py --quiet "read config.json"         # Quiet mode
```

## 🛡️ Safety Features

- **Blocked Commands**: `rm -rf /`, fork bombs, disk formatters
- **Timeouts**: 30 second max per command
- **Path Validation**: Prevents directory traversal
- **File Size Limits**: 10MB max file read
- **No sudo**: Elevated privileges blocked
- **Workspace Isolation**: All operations in dedicated directory

## 🎓 Learning Path

1. **Start Simple**: Run `python main.py` and try basic requests
2. **Run Demo**: Execute `python demo.py` to see all features
3. **Read Code**: Start with `orchestrator.py` to understand flow
4. **Try Tools**: Import and use tools directly
5. **Extend**: Add your own tools or integrate real LLM

## 🔌 Extending

### Add a New Tool

1. Create tool in `tools/my_tool.py`:
```python
from ..core_types import ToolResult

def my_tool(arg: str) -> ToolResult:
    return ToolResult(success=True, output=f"Processed: {arg}")
```

2. Register in `agents/executor.py`:
```python
ToolName.MY_TOOL: lambda args: my_tool(args['arg'])
```

3. Use it:
```python
from claude_code.tools import my_tool
result = my_tool("test")
```

### Integrate Real LLM

Replace heuristic planning in `agents/planner.py`:

```python
import anthropic

def create_plan(self, user_request: str):
    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        messages=[{"role": "user", "content": f"{PLANNER_SYSTEM_PROMPT}\n\n{user_request}"}]
    )
    # Parse and return plan
```

## 🐛 Troubleshooting

**Import errors?**
- Always set PYTHONPATH: `PYTHONPATH=.. python main.py`
- Or run from parent: `python claude_code/main.py`

**Tool failures?**
- Check workspace directory exists and is writable
- Verify command syntax for bash tool
- Check file paths are relative to workspace

**Nothing happening?**
- Add `--verbose` flag for more output
- Check that workspace has write permissions

## 📚 Next Steps

- Read the full README.md for architecture details
- Study the system prompts in `prompts.py`
- Explore tool implementations in `tools/`
- Integrate with Anthropic API for real LLM planning
- Add more tools (git, database, API calls)
- Build a web UI with Flask/FastAPI

## 💡 Tips

- Use `--workspace` to organize different projects
- Chain commands in bash: `bash("cd src && python main.py")`
- Grep supports regex: `grep(r"^class \w+", ".")`
- Check tool results: `if result.success: ...`
- Progress tracking automatic in orchestrator

---

**Happy Coding! 🎉**
