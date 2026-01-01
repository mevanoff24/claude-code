#!/usr/bin/env python3
"""
Claude Code - AI Coding Assistant

A simplified implementation of Claude Code demonstrating:
- AI-powered task planning
- Tool execution (bash, grep, file ops, web search)
- Sandboxed code execution
- Interactive terminal UI

Usage:
    # Interactive mode
    python main.py
    
    # Single request mode
    python main.py create a hello world python script
    
    # With custom workspace
    python main.py --workspace /path/to/workspace "list all python files"
"""

from claude_code import main

if __name__ == '__main__':
    main()
