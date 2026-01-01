"""Python coding skill for better code generation."""

from skills.skill_types import Skill, SkillMetadata, SkillCategory

PYTHON_SKILL = Skill(
    metadata=SkillMetadata(
        name="python_coding",
        description="Enhanced Python code generation with best practices, error handling, and modern patterns",
        category=SkillCategory.CODE,
        version="1.0.0",
        tags=["python", "coding", "best-practices"]
    ),
    guidelines="""
When writing Python code:

1. **Code Quality**
   - Use type hints for function arguments and returns
   - Follow PEP 8 style guidelines
   - Write docstrings for all functions and classes
   - Keep functions focused and single-purpose

2. **Error Handling**
   - Always use try-except for operations that can fail
   - Provide meaningful error messages
   - Return structured results (use dataclasses or named tuples)
   - Log errors appropriately

3. **Modern Python Patterns**
   - Use f-strings for formatting
   - Use pathlib for file operations
   - Use context managers (with statements)
   - Prefer list comprehensions over map/filter for readability

4. **Testing Considerations**
   - Write testable code with clear inputs/outputs
   - Avoid global state when possible
   - Use dependency injection for flexibility
   - Include example usage in docstrings
""",
    best_practices=[
        "Use type hints: `def process(data: str) -> dict:`",
        "Use dataclasses for structured data: `@dataclass class Result:`",
        "Handle errors gracefully: `try...except...else...finally`",
        "Use pathlib: `Path('file.txt').read_text()` not `open('file.txt').read()`",
        "Write descriptive variable names: `user_count` not `uc`",
        "Keep functions under 50 lines",
        "Use context managers: `with open('file') as f:`",
        "Add docstrings: Google or NumPy style",
        "Validate inputs early in functions",
        "Return early for error cases"
    ],
    common_pitfalls=[
        "Bare except clauses: Use `except Exception as e:` instead",
        "Mutable default arguments: `def func(items=[]):` is dangerous",
        "Not closing files: Always use context managers",
        "String concatenation in loops: Use join() or f-strings",
        "Not handling None values: Check with `if value is not None:`",
        "Global variables: Pass as arguments instead",
        "Hardcoded paths: Use environment variables or config",
        "Not using virtual environments",
        "Ignoring return values",
        "Deep nesting: Refactor to reduce complexity"
    ],
    examples=[
        """
```python
# Good: Type hints, error handling, structured return
from dataclasses import dataclass
from typing import Optional

@dataclass
class ProcessResult:
    success: bool
    data: Optional[dict] = None
    error: Optional[str] = None

def process_file(path: str) -> ProcessResult:
    '''Process a file and return structured result.
    
    Args:
        path: Path to file to process
        
    Returns:
        ProcessResult with success status and data or error
    '''
    try:
        from pathlib import Path
        content = Path(path).read_text()
        data = {'content': content, 'lines': len(content.split('\\n'))}
        return ProcessResult(success=True, data=data)
    except FileNotFoundError:
        return ProcessResult(success=False, error=f"File not found: {path}")
    except Exception as e:
        return ProcessResult(success=False, error=f"Error: {str(e)}")
```
""",
        """
```python
# Good: Clean class design with proper initialization
from typing import List, Optional

class DataProcessor:
    '''Process and analyze data with configurable options.'''
    
    def __init__(self, delimiter: str = ',', skip_headers: bool = True):
        self.delimiter = delimiter
        self.skip_headers = skip_headers
        self._cache: dict = {}
    
    def process(self, data: List[str]) -> dict:
        '''Process list of strings into structured data.'''
        if not data:
            return {'error': 'No data provided'}
        
        # Skip headers if configured
        start_idx = 1 if self.skip_headers else 0
        
        results = []
        for line in data[start_idx:]:
            parts = line.split(self.delimiter)
            results.append({'fields': parts, 'count': len(parts)})
        
        return {'results': results, 'total': len(results)}
```
"""
    ],
    tools_required=["bash", "write_file", "read_file"]
)
