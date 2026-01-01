#!/usr/bin/env python3
"""
Demonstration of the Agent Skills System.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from claude_code import ClaudeCode
from claude_code.skills import get_skill_manager, SkillCategory


def demo_header(title: str):
    """Print demo section header."""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70 + "\n")


def demo_1_list_skills():
    """Demo 1: List all available skills."""
    demo_header("DEMO 1: Available Skills")
    
    skill_manager = get_skill_manager()
    print(skill_manager.get_skill_summary())


def demo_2_skill_details():
    """Demo 2: Show detailed skill information."""
    demo_header("DEMO 2: Skill Details")
    
    skill_manager = get_skill_manager()
    
    # Show Python skill
    print("Python Coding Skill Details:\n")
    python_skill = skill_manager.get_skill('python_coding')
    if python_skill:
        print(python_skill.metadata.description)
        print(f"\nBest Practices ({len(python_skill.best_practices)} items):")
        for i, practice in enumerate(python_skill.best_practices[:5], 1):
            print(f"  {i}. {practice}")
        print("  ...")


def demo_3_skill_detection():
    """Demo 3: Automatic skill detection."""
    demo_header("DEMO 3: Automatic Skill Detection")
    
    skill_manager = get_skill_manager()
    
    test_requests = [
        "create a python script",
        "analyze sales data from CSV",
        "write tests for my code",
        "debug this error message",
        "build a data processor and test it"
    ]
    
    for request in test_requests:
        detected = skill_manager.detect_relevant_skills(request)
        skill_names = [s.metadata.name for s in detected]
        print(f"Request: '{request}'")
        print(f"  → Detected skills: {', '.join(skill_names) if skill_names else 'none'}")
        print()


def demo_4_skills_by_category():
    """Demo 4: Browse skills by category."""
    demo_header("DEMO 4: Skills by Category")
    
    skill_manager = get_skill_manager()
    
    for category in SkillCategory:
        skills = skill_manager.get_skills_by_category(category)
        if skills:
            print(f"\n{category.value.upper()} ({len(skills)} skills):")
            for skill in skills:
                print(f"  - {skill.metadata.name}")


def demo_5_skill_in_action():
    """Demo 5: Skills in action with orchestrator."""
    demo_header("DEMO 5: Skills in Action")
    
    print("Creating assistant with skills enabled...\n")
    assistant = ClaudeCode(
        workspace_dir="/tmp/skills_demo",
        enable_skills=True,
        verbose=False
    )
    
    # Test with a Python coding request
    print("Test 1: Python coding request")
    print("Request: 'create a simple calculator.py'\n")
    
    skill_manager = get_skill_manager()
    detected = skill_manager.detect_relevant_skills("create a simple calculator.py")
    print(f"Would activate skills: {', '.join(s.metadata.name for s in detected)}")
    print()


def demo_6_skill_guidelines():
    """Demo 6: View skill guidelines."""
    demo_header("DEMO 6: Skill Guidelines")
    
    skill_manager = get_skill_manager()
    
    # Show testing skill guidelines
    testing_skill = skill_manager.get_skill('testing')
    if testing_skill:
        print("Testing Skill - Guidelines:\n")
        print(testing_skill.guidelines)
        
        print("\n\nCommon Pitfalls to Avoid:")
        for i, pitfall in enumerate(testing_skill.common_pitfalls[:5], 1):
            print(f"  {i}. {pitfall}")


def demo_7_skill_examples():
    """Demo 7: Skill code examples."""
    demo_header("DEMO 7: Skill Code Examples")
    
    skill_manager = get_skill_manager()
    
    # Show data analysis example
    data_skill = skill_manager.get_skill('data_analysis')
    if data_skill and data_skill.examples:
        print("Data Analysis - Example Code:\n")
        print(data_skill.examples[0][:500] + "\n...")


def main():
    """Run all skill demos."""
    print("\n" + "🎯 " + "="*66 + " 🎯")
    print("   CLAUDE CODE - AGENT SKILLS SYSTEM DEMO")
    print("🎯 " + "="*66 + " 🎯\n")
    
    demos = [
        ("Available Skills", demo_1_list_skills),
        ("Skill Details", demo_2_skill_details),
        ("Automatic Detection", demo_3_skill_detection),
        ("Skills by Category", demo_4_skills_by_category),
        ("Skills in Action", demo_5_skill_in_action),
        ("Skill Guidelines", demo_6_skill_guidelines),
        ("Code Examples", demo_7_skill_examples),
    ]
    
    for i, (name, func) in enumerate(demos, 1):
        print(f"\n[{i}/{len(demos)}] {name}")
        input("Press Enter to continue...")
        
        try:
            func()
        except Exception as e:
            print(f"\n❌ Error: {e}")
        
        if i < len(demos):
            print("\n" + "-"*70)
    
    print("\n" + "="*70)
    print("  ✅ Skills Demo Complete!")
    print("="*70)
    print("\nKey Takeaways:")
    print("  • Skills provide domain-specific expertise")
    print("  • Automatically detected based on request")
    print("  • Include guidelines, best practices, and examples")
    print("  • Easy to create custom skills")
    print("  • Minimal performance impact")
    print("\nTry it: PYTHONPATH=.. python main.py")
    print("  Type 'skills' to list, 'skill <name>' for details")
    print()


if __name__ == '__main__':
    main()
