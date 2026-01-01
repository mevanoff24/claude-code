"""Skill system types and data structures."""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class SkillCategory(str, Enum):
    """Categories of skills."""
    DOCUMENT = "document"
    DATA = "data"
    CODE = "code"
    WEB = "web"
    SYSTEM = "system"
    CUSTOM = "custom"


@dataclass
class SkillMetadata:
    """Metadata for a skill."""
    name: str
    description: str
    category: SkillCategory
    version: str = "1.0.0"
    author: str = "Claude Code"
    dependencies: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)


@dataclass
class Skill:
    """A skill that enhances agent capabilities."""
    metadata: SkillMetadata
    guidelines: str  # Markdown guidelines for using this skill
    examples: List[str] = field(default_factory=list)
    best_practices: List[str] = field(default_factory=list)
    common_pitfalls: List[str] = field(default_factory=list)
    tools_required: List[str] = field(default_factory=list)
    
    def get_prompt_context(self) -> str:
        """Get context to add to agent prompts."""
        context = f"# Skill: {self.metadata.name}\n\n"
        context += f"{self.metadata.description}\n\n"
        context += "## Guidelines\n\n"
        context += self.guidelines + "\n\n"
        
        if self.best_practices:
            context += "## Best Practices\n\n"
            for practice in self.best_practices:
                context += f"- {practice}\n"
            context += "\n"
        
        if self.common_pitfalls:
            context += "## Common Pitfalls to Avoid\n\n"
            for pitfall in self.common_pitfalls:
                context += f"- ⚠️ {pitfall}\n"
            context += "\n"
        
        if self.examples:
            context += "## Examples\n\n"
            for i, example in enumerate(self.examples, 1):
                context += f"### Example {i}\n{example}\n\n"
        
        return context
