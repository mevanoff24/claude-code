"""Debugging and troubleshooting skill."""

from skills.skill_types import Skill, SkillMetadata, SkillCategory

DEBUGGING_SKILL = Skill(
    metadata=SkillMetadata(
        name="debugging",
        description="Systematic debugging, error analysis, and troubleshooting strategies",
        category=SkillCategory.CODE,
        version="1.0.0",
        tags=["debugging", "troubleshooting", "errors"]
    ),
    guidelines="""
When debugging code:

1. **Systematic Approach**
   - Read error messages carefully
   - Identify the exact line causing the issue
   - Understand what the code is trying to do
   - Form a hypothesis about the cause

2. **Investigation Techniques**
   - Add print statements at key points
   - Use logging for persistent debugging
   - Check variable types and values
   - Verify assumptions about data

3. **Common Error Patterns**
   - TypeError: Check types of variables
   - AttributeError: Object doesn't have expected attribute
   - KeyError: Dictionary key doesn't exist
   - IndexError: List index out of range
   - NameError: Variable not defined

4. **Problem-Solving Steps**
   - Isolate the problem (minimal reproduction)
   - Check inputs and outputs
   - Verify dependencies and environment
   - Test incrementally after changes
""",
    best_practices=[
        "Read the full error traceback from bottom to top",
        "Add debug prints before and after suspicious lines",
        "Use logging with different levels (DEBUG, INFO, ERROR)",
        "Check variable types: `print(type(variable))`",
        "Verify data shapes: `print(len(data))` for lists/dicts",
        "Test with simple inputs first",
        "Use assertions to validate assumptions",
        "Check for None values explicitly",
        "Verify file paths and existence",
        "Test edge cases (empty, null, max values)"
    ],
    common_pitfalls=[
        "Not reading the error message completely",
        "Assuming code works without testing",
        "Changing multiple things at once",
        "Not checking return values",
        "Ignoring warnings",
        "Not validating inputs",
        "Assuming data format without checking",
        "Not handling edge cases",
        "Debugging in production",
        "Not using version control to isolate changes"
    ],
    examples=[
        """
```python
# Good: Debugging with informative prints
def process_data(data):
    '''Process data with debugging info.'''
    print(f"DEBUG: Input type: {type(data)}")
    print(f"DEBUG: Input length: {len(data) if hasattr(data, '__len__') else 'N/A'}")
    
    if not data:
        print("DEBUG: Empty data received")
        return None
    
    try:
        result = []
        for i, item in enumerate(data):
            print(f"DEBUG: Processing item {i}: {item}")
            processed = item.upper()
            result.append(processed)
            print(f"DEBUG: Processed to: {processed}")
        
        print(f"DEBUG: Final result length: {len(result)}")
        return result
        
    except AttributeError as e:
        print(f"ERROR: Item doesn't have upper() method: {e}")
        print(f"DEBUG: Problem item type: {type(item)}")
        raise
    except Exception as e:
        print(f"ERROR: Unexpected error: {e}")
        print(f"DEBUG: Problem at index: {i}")
        raise
```
""",
        """
```python
# Good: Defensive coding with validation
def divide_numbers(a, b):
    '''Divide two numbers with comprehensive validation.
    
    Args:
        a: Numerator
        b: Denominator
        
    Returns:
        Result of division
        
    Raises:
        TypeError: If inputs are not numbers
        ValueError: If denominator is zero
    '''
    # Validate types
    if not isinstance(a, (int, float)):
        raise TypeError(f"Numerator must be number, got {type(a)}")
    if not isinstance(b, (int, float)):
        raise TypeError(f"Denominator must be number, got {type(b)}")
    
    # Validate values
    if b == 0:
        raise ValueError("Cannot divide by zero")
    
    # Add debugging info
    print(f"DEBUG: Dividing {a} by {b}")
    result = a / b
    print(f"DEBUG: Result: {result}")
    
    return result

# Usage with error handling
try:
    result = divide_numbers(10, 2)
    print(f"Success: {result}")
except (TypeError, ValueError) as e:
    print(f"Error: {e}")
    # Handle error appropriately
```
""",
        """
```python
# Good: Debugging data structures
def analyze_dict(data):
    '''Debug a dictionary structure.'''
    print("=== Dictionary Analysis ===")
    print(f"Type: {type(data)}")
    print(f"Is dict: {isinstance(data, dict)}")
    
    if not isinstance(data, dict):
        print("ERROR: Not a dictionary!")
        return
    
    print(f"Keys: {list(data.keys())}")
    print(f"Length: {len(data)}")
    
    for key, value in data.items():
        print(f"  {key}: {type(value)} = {value}")
        
        # Check for nested structures
        if isinstance(value, dict):
            print(f"    Nested dict with {len(value)} keys")
        elif isinstance(value, list):
            print(f"    List with {len(value)} items")
    
    print("=== End Analysis ===")
```
"""
    ],
    tools_required=["bash", "read_file", "grep"]
)
