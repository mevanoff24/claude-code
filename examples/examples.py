#!/usr/bin/env python3
"""
Example usage of Claude Code showing various capabilities.
"""

from claude_code import ClaudeCode
from claude_code.tools import bash, read_file, write_file, grep


def example_1_basic_usage():
    """Example 1: Basic usage with a simple request."""
    print("\n" + "="*60)
    print("EXAMPLE 1: Basic Usage")
    print("="*60)
    
    assistant = ClaudeCode(workspace_dir="/tmp/example1")
    assistant.run("create a hello world python script")


def example_2_tool_usage():
    """Example 2: Direct tool usage."""
    print("\n" + "="*60)
    print("EXAMPLE 2: Direct Tool Usage")
    print("="*60)
    
    workspace = "/tmp/example2"
    
    # Create a file
    result = write_file("test.py", 'print("Hello from tool!")', workspace_dir=workspace)
    print(f"\nWrite result: {result}")
    
    # Read it back
    result = read_file("test.py", workspace_dir=workspace)
    print(f"\nRead result: {result}")
    
    # Execute it
    result = bash("python test.py", workspace_dir=workspace)
    print(f"\nBash result: {result}")


def example_3_grep_search():
    """Example 3: Using grep to search code."""
    print("\n" + "="*60)
    print("EXAMPLE 3: Pattern Search")
    print("="*60)
    
    workspace = "/tmp/example3"
    
    # Create some Python files
    write_file("module1.py", """
def hello():
    print("Hello")

def world():
    print("World")
""", workspace_dir=workspace)
    
    write_file("module2.py", """
def greet(name):
    print(f"Hello, {name}")

class Greeter:
    def greet(self):
        print("Hi!")
""", workspace_dir=workspace)
    
    # Search for function definitions
    result = grep(r"def \w+", ".", workspace_dir=workspace)
    print(f"\nFound function definitions:\n{result}")


def example_4_orchestrator():
    """Example 4: Using the full orchestrator."""
    print("\n" + "="*60)
    print("EXAMPLE 4: Full Orchestrator")
    print("="*60)
    
    assistant = ClaudeCode(
        workspace_dir="/tmp/example4",
        verbose=True
    )
    
    # Execute a more complex request
    assistant.run("create a python script called calculator.py with add and multiply functions")


def example_5_error_handling():
    """Example 5: Error handling and recovery."""
    print("\n" + "="*60)
    print("EXAMPLE 5: Error Handling")
    print("="*60)
    
    workspace = "/tmp/example5"
    
    # Try to read non-existent file
    result = read_file("nonexistent.txt", workspace_dir=workspace)
    print(f"\nReading non-existent file: {result}")
    
    # Try dangerous command
    result = bash("rm -rf /", workspace_dir=workspace)
    print(f"\nDangerous command blocked: {result}")
    
    # Try command timeout
    result = bash("sleep 100", workspace_dir=workspace)
    print(f"\nTimeout handling: {result}")


def main():
    """Run all examples."""
    examples = [
        ("Basic Usage", example_2_tool_usage),
        ("Pattern Search", example_3_grep_search),
        ("Error Handling", example_5_error_handling),
        ("Full Orchestrator", example_4_orchestrator),
    ]
    
    print("\n" + "🚀 Claude Code Examples" + "\n")
    print("Available examples:")
    for i, (name, _) in enumerate(examples, 1):
        print(f"  {i}. {name}")
    
    print("\nRunning all examples...\n")
    
    for name, func in examples:
        try:
            func()
        except Exception as e:
            print(f"Error in {name}: {e}")
        print("\n")
    
    print("✅ Examples complete!")


if __name__ == '__main__':
    main()
