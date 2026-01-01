"""Terminal-based streaming UI."""

import sys
import time
from typing import Optional, Callable
from ..core_types import PlanStep, ToolResult


class TerminalUI:
    """Terminal-based streaming interface."""
    
    def __init__(self, verbose: bool = True):
        """Initialize terminal UI.
        
        Args:
            verbose: Show detailed output
        """
        self.verbose = verbose
        self.step_count = 0
    
    def print_header(self, text: str):
        """Print a section header."""
        print(f"\n{'='*60}", flush=True)
        print(f"  {text}", flush=True)
        print(f"{'='*60}\n", flush=True)
    
    def print_step_start(self, step: PlanStep):
        """Print step start notification.
        
        Args:
            step: The step being started
        """
        self.step_count += 1
        print(f"\n▶ Step {step.id}: {step.description}", flush=True)
        if self.verbose and step.tool:
            print(f"  Tool: {step.tool.value}", flush=True)
            if step.arguments:
                print(f"  Args: {step.arguments}", flush=True)
        print("", flush=True)
    
    def print_step_result(self, step: PlanStep, result: ToolResult, interpretation: str):
        """Print step result.
        
        Args:
            step: The executed step
            result: The execution result
            interpretation: Human-readable interpretation
        """
        if result.success:
            print(f"✓ Success", flush=True)
        else:
            print(f"✗ Failed", flush=True)
        
        if self.verbose:
            print(f"\n{interpretation}", flush=True)
        else:
            # Just print a summary
            if result.success:
                print(f"  {step.description} - done", flush=True)
            else:
                print(f"  Error: {result.error}", flush=True)
        
        print("", flush=True)
    
    def print_plan_summary(self, plan_summary: str):
        """Print plan summary.
        
        Args:
            plan_summary: Formatted plan summary
        """
        print(f"\n{plan_summary}\n", flush=True)
    
    def print_error(self, error: str):
        """Print an error message.
        
        Args:
            error: Error message
        """
        print(f"\n❌ Error: {error}\n", flush=True)
    
    def print_completion(self, success: bool, message: str):
        """Print completion message.
        
        Args:
            success: Whether execution was successful
            message: Completion message
        """
        if success:
            print(f"\n✅ {message}\n", flush=True)
        else:
            print(f"\n⚠️  {message}\n", flush=True)
    
    def prompt_user(self, message: str, default: str = "y") -> str:
        """Prompt user for input.
        
        Args:
            message: Prompt message
            default: Default value
            
        Returns:
            User input
        """
        try:
            response = input(f"{message} [{default}]: ").strip()
            return response if response else default
        except (KeyboardInterrupt, EOFError):
            return default
    
    def stream_text(self, text: str, delay: float = 0.01):
        """Stream text character by character.
        
        Args:
            text: Text to stream
            delay: Delay between characters
        """
        for char in text:
            print(char, end='', flush=True)
            if delay > 0:
                time.sleep(delay)
        print("", flush=True)
    
    def show_thinking(self, message: str = "Thinking"):
        """Show a thinking animation.
        
        Args:
            message: Message to display
        """
        animation = "|/-\\"
        for i in range(10):
            print(f"\r{message}... {animation[i % len(animation)]}", end='', flush=True)
            time.sleep(0.1)
        print(f"\r{message}... done" + " " * 10, flush=True)
    
    def print_info(self, message: str):
        """Print an info message.
        
        Args:
            message: Info message
        """
        print(f"ℹ️  {message}", flush=True)
    
    def print_warning(self, message: str):
        """Print a warning message.
        
        Args:
            message: Warning message
        """
        print(f"⚠️  {message}", flush=True)
    
    def clear_line(self):
        """Clear the current line."""
        print("\r" + " " * 80 + "\r", end='', flush=True)


class ProgressIndicator:
    """Show progress during long operations."""
    
    def __init__(self, total: int, description: str = "Progress"):
        """Initialize progress indicator.
        
        Args:
            total: Total number of steps
            description: Description of the operation
        """
        self.total = total
        self.current = 0
        self.description = description
    
    def update(self, increment: int = 1):
        """Update progress.
        
        Args:
            increment: Amount to increment
        """
        self.current += increment
        self._render()
    
    def _render(self):
        """Render progress bar."""
        if self.total == 0:
            percent = 100
        else:
            percent = int((self.current / self.total) * 100)
        
        bar_length = 40
        filled = int((percent / 100) * bar_length)
        bar = '█' * filled + '░' * (bar_length - filled)
        
        print(f"\r{self.description}: [{bar}] {percent}% ({self.current}/{self.total})", end='', flush=True)
        
        if self.current >= self.total:
            print("", flush=True)  # New line when complete
