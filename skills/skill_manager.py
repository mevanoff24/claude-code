"""Skill manager for loading and applying skills."""

from typing import Dict, List, Optional, Any
from .skill_types import Skill, SkillCategory
from .python_skill import PYTHON_SKILL
from .data_analysis_skill import DATA_ANALYSIS_SKILL
from .testing_skill import TESTING_SKILL
from .debugging_skill import DEBUGGING_SKILL


class SkillManager:
    """Manage and apply skills to enhance agent capabilities."""

    def __init__(self):
        """Initialize skill manager with built-in skills."""
        self.skills: Dict[str, Skill] = {}

        # Register built-in skills
        self.register_skill(PYTHON_SKILL)
        self.register_skill(DATA_ANALYSIS_SKILL)
        self.register_skill(TESTING_SKILL)
        self.register_skill(DEBUGGING_SKILL)

    def register_skill(self, skill: Skill):
        """Register a skill.

        Args:
            skill: Skill to register
        """
        self.skills[skill.metadata.name] = skill

    def get_skill(self, name: str) -> Optional[Skill]:
        """Get a skill by name.

        Args:
            name: Skill name

        Returns:
            Skill if found, None otherwise
        """
        return self.skills.get(name)

    def list_skills(self) -> List[Skill]:
        """Get all registered skills.

        Returns:
            List of all skills
        """
        return list(self.skills.values())

    def get_skills_by_category(self, category: SkillCategory) -> List[Skill]:
        """Get skills by category.

        Args:
            category: Skill category

        Returns:
            List of skills in category
        """
        return [s for s in self.skills.values() if s.metadata.category == category]

    def detect_relevant_skills(self, request: str) -> List[Skill]:
        """Detect relevant skills based on user request.

        Args:
            request: User request text

        Returns:
            List of potentially relevant skills
        """
        relevant = []
        request_lower = request.lower()

        # Check for keywords
        keywords = {
            'python_coding': ['python', 'code', 'script', 'function', 'class'],
            'data_analysis': ['data', 'analyze', 'csv', 'dataframe', 'pandas', 'statistics'],
            'testing': ['test', 'pytest', 'unittest', 'validate', 'check'],
            'debugging': ['debug', 'error', 'fix', 'bug', 'issue', 'problem']
        }

        for skill_name, skill_keywords in keywords.items():
            if any(keyword in request_lower for keyword in skill_keywords):
                skill = self.get_skill(skill_name)
                if skill:
                    relevant.append(skill)

        return relevant

    def detect_skills_semantic(self, request: str, llm: Any) -> List[Skill]:
        """Detect relevant skills using LLM-based semantic routing.

        This uses the LLM to intelligently analyze the request and select
        skills based on meaning and intent, not just keywords.

        Args:
            request: User request text
            llm: LLM provider instance (must have generate_json method)

        Returns:
            List of relevant Skill objects

        Example:
            Request: "My script is throwing weird errors"
            Keywords would miss this, but LLM understands it needs debugging
        """
        # Build catalog of available skills for the LLM
        skills_catalog = []
        for name, skill in self.skills.items():
            entry = f"- Name: {name}\n  Description: {skill.metadata.description}\n  Category: {skill.metadata.category.value}"
            skills_catalog.append(entry)

        catalog_str = "\n".join(skills_catalog)

        # Import the routing prompt
        from ..prompts import SKILL_ROUTER_SYSTEM_PROMPT

        # Construct the routing prompt
        user_prompt = f"""Available Skills:
{catalog_str}

User Request: "{request}"

Analyze the request and determine which skills are DIRECTLY needed to complete it.
Consider the user's intent and the actual work required.
Return a JSON list of skill names only.

Example responses:
["python_coding"] - for writing Python code
["debugging", "python_coding"] - for fixing Python errors
["data_analysis"] - for working with data/CSV files
["testing", "python_coding"] - for writing tests
[] - if no specialized skills needed
"""

        # Ask the LLM to route
        try:
            print("  🤔 Using LLM to route skills...")
            selected_names = llm.generate_json(user_prompt, SKILL_ROUTER_SYSTEM_PROMPT)

            # Map names back to Skill objects
            relevant_skills = []
            if isinstance(selected_names, list):
                for name in selected_names:
                    skill = self.get_skill(name)
                    if skill:
                        relevant_skills.append(skill)
                        print(f"  ✓ Activated skill: {name}")
                    else:
                        print(f"  ⚠️ Router selected unknown skill: {name}")

            return relevant_skills

        except Exception as e:
            print(f"  ⚠️ Semantic skill routing failed: {e}")
            print("  → Falling back to keyword-based detection")
            # Fallback to keyword method if LLM fails
            return self.detect_relevant_skills(request)

    def get_prompt_enhancement(self, skills: List[Skill]) -> str:
        """Get prompt enhancement from multiple skills.

        Args:
            skills: List of skills to apply

        Returns:
            Combined prompt context
        """
        if not skills:
            return ""

        enhancement = "\n# ACTIVE SKILLS\n\n"
        enhancement += "You have the following specialized skills available:\n\n"

        for skill in skills:
            enhancement += f"## {skill.metadata.name}\n"
            enhancement += f"{skill.metadata.description}\n\n"

        enhancement += "\n# SKILL GUIDELINES\n\n"

        for skill in skills:
            enhancement += skill.get_prompt_context()
            enhancement += "\n---\n\n"

        return enhancement

    def get_skill_summary(self) -> str:
        """Get a summary of all available skills.

        Returns:
            Formatted summary string
        """
        summary = "Available Skills:\n\n"

        by_category: Dict[SkillCategory, List[Skill]] = {}
        for skill in self.skills.values():
            if skill.metadata.category not in by_category:
                by_category[skill.metadata.category] = []
            by_category[skill.metadata.category].append(skill)

        for category in sorted(by_category.keys(), key=lambda x: x.value):
            summary += f"\n{category.value.upper()}:\n"
            for skill in by_category[category]:
                summary += f"  - {skill.metadata.name}: {skill.metadata.description}\n"

        return summary


# Global skill manager instance
_skill_manager = SkillManager()


def get_skill_manager() -> SkillManager:
    """Get the global skill manager instance."""
    return _skill_manager