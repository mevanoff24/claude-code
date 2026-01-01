#!/usr/bin/env python3
"""
Test suite for Claude Code.

Run this to validate that all components work correctly.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from claude_code.tools import bash, read_file, write_file, grep, todo_create, todo_update, todo_list
from claude_code.core_types import ToolResult
from claude_code import ClaudeCode


class TestRunner:
    """Simple test runner."""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.tests = []
    
    def test(self, name: str, func):
        """Run a test."""
        try:
            func()
            self.passed += 1
            print(f"✓ {name}")
        except AssertionError as e:
            self.failed += 1
            print(f"✗ {name}: {e}")
        except Exception as e:
            self.failed += 1
            print(f"✗ {name}: Unexpected error: {e}")
    
    def summary(self):
        """Print test summary."""
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"Tests: {total} | Passed: {self.passed} | Failed: {self.failed}")
        print(f"{'='*60}\n")
        
        if self.failed == 0:
            print("🎉 All tests passed!")
            return True
        else:
            print(f"❌ {self.failed} test(s) failed")
            return False


def test_bash_tool():
    """Test bash tool."""
    workspace = "/tmp/test_bash"
    
    # Success case
    result = bash("echo test", workspace_dir=workspace)
    assert result.success, "Bash should succeed"
    assert "test" in result.output, "Output should contain 'test'"
    
    # Blocked command
    result = bash("rm -rf /", workspace_dir=workspace)
    assert not result.success, "Dangerous command should be blocked"
    assert "blocked" in result.error.lower(), "Error should mention blocking"


def test_file_operations():
    """Test file read/write."""
    workspace = "/tmp/test_files"
    
    # Write file
    result = write_file("test.txt", "Hello, World!", workspace_dir=workspace)
    assert result.success, "Write should succeed"
    
    # Read file
    result = read_file("test.txt", workspace_dir=workspace)
    assert result.success, "Read should succeed"
    assert result.output == "Hello, World!", "Content should match"
    
    # Read non-existent
    result = read_file("nonexistent.txt", workspace_dir=workspace)
    assert not result.success, "Read non-existent should fail"


def test_grep_tool():
    """Test grep search."""
    workspace = "/tmp/test_grep"
    
    # Create test file
    write_file("test.py", """
def hello():
    print("hello")

def world():
    print("world")
""", workspace_dir=workspace)
    
    # Search for functions
    result = grep(r"^def ", "test.py", workspace_dir=workspace)
    assert result.success, "Grep should succeed"
    assert result.metadata['match_count'] == 2, "Should find 2 functions"


def test_todo_management():
    """Test todo operations."""
    # Create
    result = todo_create("Test task 1")
    assert result.success, "Todo create should succeed"
    
    result = todo_create("Test task 2")
    assert result.success, "Todo create should succeed"
    
    # List
    result = todo_list()
    assert result.success, "Todo list should succeed"
    assert "Test task 1" in result.output, "Should contain task 1"
    assert "Test task 2" in result.output, "Should contain task 2"


def test_safety_features():
    """Test safety mechanisms."""
    workspace = "/tmp/test_safety"
    
    # Path traversal
    result = write_file("../../escape.txt", "content", workspace_dir=workspace)
    assert not result.success, "Path traversal should be blocked"
    
    # Timeout
    result = bash("sleep 35", workspace_dir=workspace)
    assert not result.success, "Long command should timeout"
    # Error message varies but should indicate failure
    assert result.error is not None, "Should have error message"


def test_tool_result_structure():
    """Test ToolResult data structure."""
    result = ToolResult(
        success=True,
        output="test output",
        metadata={'key': 'value'}
    )
    
    assert result.success == True
    assert result.output == "test output"
    assert result.error is None
    assert result.metadata['key'] == 'value'


def test_orchestrator():
    """Test full orchestrator."""
    workspace = "/tmp/test_orchestrator"
    
    assistant = ClaudeCode(workspace_dir=workspace, verbose=False)
    success = assistant.run("create a test file")
    
    assert success, "Orchestrator should complete successfully"


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("  CLAUDE CODE - TEST SUITE")
    print("="*60 + "\n")
    
    runner = TestRunner()
    
    # Run tests
    runner.test("Bash Tool", test_bash_tool)
    runner.test("File Operations", test_file_operations)
    runner.test("Grep Tool", test_grep_tool)
    runner.test("Todo Management", test_todo_management)
    runner.test("Safety Features", test_safety_features)
    runner.test("ToolResult Structure", test_tool_result_structure)
    runner.test("Full Orchestrator", test_orchestrator)
    
    # Summary
    success = runner.summary()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
