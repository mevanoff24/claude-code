#!/usr/bin/env python3
"""
Comprehensive demo of Claude Code capabilities.

This demonstrates all major features:
- Tool execution (bash, grep, file ops)
- Planning and execution
- Error handling
- Todo management
- Streaming UI
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from claude_code import ClaudeCode
from claude_code.tools import bash, read_file, write_file, grep, todo_create, todo_list
from claude_code.core_types import ToolResult


def demo_header(title: str):
    """Print a demo section header."""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70 + "\n")


def demo_1_basic_tools():
    """Demo 1: Basic tool usage."""
    demo_header("DEMO 1: Basic Tool Usage")
    
    workspace = "/tmp/demo1_tools"
    
    print("1. Creating a Python file...")
    result = write_file("demo.py", """#!/usr/bin/env python3
print("Hello from Claude Code!")
print("This is a demo script")

def greet(name):
    return f"Hello, {name}!"

if __name__ == "__main__":
    print(greet("World"))
""", workspace_dir=workspace)
    print(f"   {result}\n")
    
    print("2. Reading the file back...")
    result = read_file("demo.py", workspace_dir=workspace)
    print(f"   File has {result.metadata.get('lines')} lines\n")
    
    print("3. Executing the Python script...")
    result = bash("python demo.py", workspace_dir=workspace)
    print(f"   Output:\n   {result.output}\n")
    
    print("4. Searching for function definitions...")
    result = grep(r"^def ", "demo.py", workspace_dir=workspace)
    print(f"   Found {result.metadata.get('match_count')} functions")
    print(f"   {result.output}\n")


def demo_2_error_handling():
    """Demo 2: Error handling and safety."""
    demo_header("DEMO 2: Error Handling & Safety")
    
    workspace = "/tmp/demo2_safety"
    
    print("1. Trying to read non-existent file...")
    result = read_file("nonexistent.txt", workspace_dir=workspace)
    print(f"   Success: {result.success}")
    print(f"   Error: {result.error}\n")
    
    print("2. Trying a blocked dangerous command...")
    result = bash("rm -rf /", workspace_dir=workspace)
    print(f"   Success: {result.success}")
    print(f"   Error: {result.error}\n")
    
    print("3. Testing command timeout (this will timeout)...")
    result = bash("sleep 35", workspace_dir=workspace)
    print(f"   Success: {result.success}")
    print(f"   Error: {result.error}\n")
    
    print("4. Testing path traversal protection...")
    result = write_file("../../escape.txt", "hacked", workspace_dir=workspace)
    print(f"   Success: {result.success}")
    if not result.success:
        print(f"   Blocked: {result.error}\n")


def demo_3_todo_management():
    """Demo 3: Todo management."""
    demo_header("DEMO 3: Todo Management")
    
    print("1. Creating todos for a multi-step task...")
    todo_create("Set up project structure")
    todo_create("Write core functionality")
    todo_create("Add tests")
    todo_create("Write documentation")
    print()
    
    print("2. Listing all todos...")
    result = todo_list()
    print(result.output)
    print()


def demo_4_orchestrator():
    """Demo 4: Full orchestrator with planning and execution."""
    demo_header("DEMO 4: Full Orchestrator (Planning + Execution)")
    
    assistant = ClaudeCode(
        workspace_dir="/tmp/demo4_orchestrator",
        verbose=True
    )
    
    print("Executing: 'create a python script that calculates fibonacci numbers'\n")
    assistant.run("create a python script that calculates fibonacci numbers")


def demo_5_grep_patterns():
    """Demo 5: Advanced grep patterns."""
    demo_header("DEMO 5: Advanced Pattern Searching")
    
    workspace = "/tmp/demo5_grep"
    
    # Create test files
    write_file("app.py", """
import os
import sys
from typing import List

class Application:
    def __init__(self):
        self.name = "Demo App"
    
    def run(self):
        print("Running application")
        
    def stop(self):
        print("Stopping application")

def main():
    app = Application()
    app.run()
""", workspace_dir=workspace)
    
    write_file("utils.py", """
import json
import logging

def load_config(path: str):
    with open(path) as f:
        return json.load(f)

def setup_logging():
    logging.basicConfig(level=logging.INFO)
""", workspace_dir=workspace)
    
    print("1. Finding all import statements...")
    result = grep(r"^import |^from ", ".", workspace_dir=workspace)
    print(f"   {result.output}\n")
    
    print("2. Finding all class definitions...")
    result = grep(r"^class ", ".", workspace_dir=workspace)
    print(f"   {result.output}\n")
    
    print("3. Finding all function definitions...")
    result = grep(r"^def ", ".", workspace_dir=workspace)
    print(f"   {result.output}\n")


def demo_6_bash_commands():
    """Demo 6: Various bash commands."""
    demo_header("DEMO 6: Bash Command Execution")
    
    workspace = "/tmp/demo6_bash"
    
    # Create test structure
    bash("mkdir -p src tests docs", workspace_dir=workspace)
    bash("touch src/__init__.py src/main.py", workspace_dir=workspace)
    bash("touch tests/test_main.py", workspace_dir=workspace)
    bash("echo '# My Project' > README.md", workspace_dir=workspace)
    
    print("1. Listing directory structure...")
    result = bash("ls -la", workspace_dir=workspace)
    print(result.output + "\n")
    
    print("2. Finding all Python files...")
    result = bash("find . -name '*.py'", workspace_dir=workspace)
    print(result.output + "\n")
    
    print("3. Counting lines in README...")
    result = bash("wc -l README.md", workspace_dir=workspace)
    print(result.output + "\n")
    
    print("4. Showing disk usage...")
    result = bash("du -sh .", workspace_dir=workspace)
    print(result.output + "\n")


def main():
    """Run all demos."""
    print("\n" + "🚀 " + "="*66 + " 🚀")
    print("   CLAUDE CODE - COMPREHENSIVE DEMONSTRATION")
    print("🚀 " + "="*66 + " 🚀\n")
    
    demos = [
        ("Basic Tool Usage", demo_1_basic_tools),
        ("Error Handling & Safety", demo_2_error_handling),
        ("Todo Management", demo_3_todo_management),
        ("Advanced Pattern Searching", demo_5_grep_patterns),
        ("Bash Command Execution", demo_6_bash_commands),
        ("Full Orchestrator", demo_4_orchestrator),
    ]
    
    for i, (name, func) in enumerate(demos, 1):
        print(f"\n[{i}/{len(demos)}] Running: {name}")
        input("Press Enter to continue...")
        
        try:
            func()
        except Exception as e:
            print(f"\n❌ Error in {name}: {e}")
        
        if i < len(demos):
            print("\n" + "-"*70)
    
    print("\n" + "="*70)
    print("  ✅ All demos completed!")
    print("="*70 + "\n")


if __name__ == '__main__':
    main()
