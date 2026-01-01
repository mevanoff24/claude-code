# Agent Skills System

## Overview

Claude Code includes an **Agent Skills System** that provides specialized domain knowledge to enhance the agent's capabilities. Skills are modular knowledge modules that can be automatically detected and applied based on the task at hand.

## What are Agent Skills?

Agent Skills are structured knowledge bundles that contain:
- **Guidelines**: Best practices and patterns for specific domains
- **Best Practices**: Proven techniques and approaches
- **Common Pitfalls**: Mistakes to avoid
- **Examples**: Code samples demonstrating patterns
- **Tool Requirements**: Which tools are needed

## Built-in Skills

### 1. Python Coding
**Category**: Code  
**Triggers**: python, code, script, function, class

Provides guidance on:
- Type hints and modern Python patterns
- Error handling best practices
- Code quality and readability
- Testing considerations

### 2. Data Analysis
**Category**: Data  
**Triggers**: data, analyze, csv, dataframe, pandas, statistics

Covers:
- Data loading and validation
- Data cleaning and transformation
- Pandas best practices
- Statistical analysis patterns

### 3. Testing
**Category**: Code  
**Triggers**: test, pytest, unittest, validate, check

Includes:
- Test structure (AAA pattern)
- Test coverage strategies
- Mocking and fixtures
- Test organization

### 4. Debugging
**Category**: Code  
**Triggers**: debug, error, fix, bug, issue, problem

Teaches:
- Systematic debugging approach
- Error analysis techniques
- Common error patterns
- Investigation strategies

## How Skills Work

### Automatic Detection

Skills are automatically detected based on keywords in your request:

```python
# Request: "create a python script to analyze sales data"
# Detected skills: python_coding, data_analysis
```

### Skill Enhancement

When skills are detected, they:
1. Add relevant guidelines to the agent's context
2. Provide best practices for the task
3. Warn about common pitfalls
4. Offer code examples

### Manual Control

You can also manually interact with skills:

```bash
# List all available skills
Request: skills

# View details of a specific skill
Request: skill python_coding
```

## Using Skills

### In Interactive Mode

```bash
$ PYTHONPATH=.. python main.py

Request: skills
[Shows list of available skills]

Request: skill data_analysis
[Shows detailed data_analysis skill info]

Request: analyze this CSV file
Active skills: data_analysis
[Executes with data_analysis skill guidance]
```

### Programmatically

```python
from claude_code import ClaudeCode
from claude_code.skills import get_skill_manager

# Create assistant with skills
assistant = ClaudeCode(enable_skills=True)

# List skills
skill_manager = get_skill_manager()
print(skill_manager.get_skill_summary())

# Get specific skill
skill = skill_manager.get_skill('python_coding')
print(skill.get_prompt_context())
```

## Creating Custom Skills

You can create your own skills:

```python
from claude_code.skills import Skill, SkillMetadata, SkillCategory

my_skill = Skill(
    metadata=SkillMetadata(
        name="web_scraping",
        description="Best practices for web scraping",
        category=SkillCategory.WEB,
        tags=["scraping", "beautifulsoup", "requests"]
    ),
    guidelines="""
When scraping websites:
1. Check robots.txt first
2. Add delays between requests
3. Handle errors gracefully
4. Respect rate limits
    """,
    best_practices=[
        "Use session objects for connection pooling",
        "Set user agent headers",
        "Parse with BeautifulSoup or lxml"
    ],
    common_pitfalls=[
        "Not handling dynamic content (needs Selenium)",
        "Ignoring rate limits",
        "Not handling connection errors"
    ],
    examples=[
        '''
```python
import requests
from bs4 import BeautifulSoup

def scrape_page(url):
    headers = {'User-Agent': 'MyBot/1.0'}
    response = requests.get(url, headers=headers, timeout=10)
    soup = BeautifulSoup(response.content, 'html.parser')
    return soup.find_all('div', class_='content')
```
        '''
    ]
)

# Register the skill
from claude_code.skills import get_skill_manager
get_skill_manager().register_skill(my_skill)
```

## Skill Categories

Skills are organized by category:

- **CODE**: Programming and software development
- **DATA**: Data analysis and processing
- **WEB**: Web-related tasks
- **SYSTEM**: System administration
- **DOCUMENT**: Document processing
- **CUSTOM**: User-defined skills

## Benefits of Skills

### For Users
- Better code quality automatically
- Fewer common mistakes
- Best practices applied consistently
- Domain-specific guidance

### For Developers
- Modular knowledge management
- Easy to add new domains
- Reusable across tasks
- Testable guidelines

## Skill Detection Examples

```python
Request: "create a python function"
→ Activates: python_coding

Request: "analyze sales data from CSV"  
→ Activates: data_analysis

Request: "write tests for my calculator"
→ Activates: testing, python_coding

Request: "debug this error message"
→ Activates: debugging

Request: "create and test a data processor"
→ Activates: python_coding, data_analysis, testing
```

## Skill Architecture

```
┌─────────────────────────────────────┐
│      Skill Manager                  │
│  - Register skills                  │
│  - Detect relevant skills           │
│  - Apply to agent context           │
└─────────────┬───────────────────────┘
              │
              ├─→ Python Skill
              ├─→ Data Analysis Skill
              ├─→ Testing Skill
              ├─→ Debugging Skill
              └─→ Custom Skills...
```

## Advanced Usage

### Conditional Skills

Apply skills only for certain tasks:

```python
assistant = ClaudeCode(enable_skills=True)

# Skills auto-detected based on request
assistant.run("write a data analysis script")
# Automatically uses: python_coding + data_analysis
```

### Skill Chaining

Multiple skills can be active simultaneously:

```python
# Request involves coding, testing, and data
Request: "create a tested data processor"

# Active skills:
# - python_coding (for structure)
# - testing (for test patterns)  
# - data_analysis (for data handling)
```

### Disabling Skills

```python
# Disable skills system
assistant = ClaudeCode(enable_skills=False)

# Or disable for specific request
# (Not currently implemented, but could be added)
```

## Performance Impact

Skills have minimal performance impact:
- Detection: <1ms (keyword matching)
- Context addition: ~2-5KB per skill
- No runtime overhead
- Applied only when relevant

## Future Enhancements

Planned improvements:
1. **More Skills**: API development, security, DevOps
2. **Skill Learning**: Adapt based on user patterns
3. **Custom Triggers**: User-defined detection rules
4. **Skill Conflicts**: Handle overlapping guidance
5. **Skill Versioning**: Update and rollback
6. **Skill Analytics**: Track effectiveness

## Best Practices

### When to Create Skills
- Domain requires specialized knowledge
- Patterns repeat across tasks
- Common mistakes are predictable
- Best practices are established

### When Not to Create Skills
- Very simple domains
- Rapidly changing practices
- One-off tasks
- Already covered by existing skills

## Examples in Action

### Example 1: Python Script with Skills

```bash
Request: create a python script to process CSV data

Active skills: python_coding, data_analysis

# Output includes:
# - Type hints (from python_coding)
# - Pandas best practices (from data_analysis)
# - Error handling (from both)
# - Data validation (from data_analysis)
```

### Example 2: Testing with Skills

```bash
Request: write tests for my calculator class

Active skills: testing, python_coding

# Output includes:
# - AAA pattern (from testing)
# - Pytest fixtures (from testing)
# - Type hints (from python_coding)
# - Clear test names (from testing)
```

### Example 3: Debugging with Skills

```bash
Request: help me debug this error

Active skills: debugging, python_coding

# Output includes:
# - Systematic approach (from debugging)
# - Print statements strategy (from debugging)
# - Error handling patterns (from python_coding)
# - Investigation techniques (from debugging)
```

## Summary

The Agent Skills System provides:
- ✅ Automatic domain expertise
- ✅ Consistent best practices
- ✅ Reduced common errors
- ✅ Better code quality
- ✅ Modular knowledge
- ✅ Easy extensibility

Skills make Claude Code smarter at specific tasks while keeping the core system simple and focused.
