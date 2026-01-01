"""Planning agent with improved LLM integration and error handling."""

import json
from typing import List, Dict, Any, Optional
from ..core_types import PlanStep, ToolName, ToolResult
from ..prompts import PLANNER_SYSTEM_PROMPT
from ..llm_providers import BaseLLMProvider, LLMProvider, create_llm_provider


class PlanningAgent:
    """Agent responsible for creating and managing execution plans using LLMs."""

    def __init__(
            self,
            workspace_dir: str = "/tmp/claude_code_workspace",
            llm_provider: Optional[BaseLLMProvider] = None,
            provider_type: LLMProvider = LLMProvider.MOCK,
            api_key: Optional[str] = None,
            model: Optional[str] = None,
            mcp_manager=None
    ):
        """Initialize planning agent.

        Args:
            workspace_dir: Workspace directory for tools
            llm_provider: Pre-configured LLM provider (overrides other params)
            provider_type: Type of LLM provider to use
            api_key: API key for LLM provider
            model: Model name to use
            mcp_manager: Optional MCP manager for tool discovery
        """
        self.workspace_dir = workspace_dir
        self.current_plan: List[PlanStep] = []
        self.step_counter = 0
        self.failed_attempts = []  # Track what we've tried
        self.mcp_manager = mcp_manager

        # Initialize LLM provider
        if llm_provider:
            self.llm = llm_provider
        else:
            self.llm = create_llm_provider(provider_type, api_key, model)

    def create_plan(self, user_request: str, context: Optional[Dict[str, Any]] = None,
                    conversation_history: Optional[List[Dict]] = None) -> List[PlanStep]:
        """Create an execution plan from a user request using LLM.

        Args:
            user_request: The user's coding request
            context: Additional context (current state, previous results, etc.)
            conversation_history: Previous conversation messages for multi-turn context

        Returns:
            List of execution steps
        """
        try:
            # Build prompt for LLM with environment context
            prompt = self._build_planning_prompt(user_request, context)

            # Get plan from LLM with conversation history
            plan_data = self.llm.generate_json(
                prompt,
                PLANNER_SYSTEM_PROMPT,
                conversation_history=conversation_history
            )

            # Convert to PlanStep objects
            plan = []
            for step_data in plan_data:
                self.step_counter += 1

                # Validate and convert tool name
                tool_name = step_data.get('tool')
                try:
                    tool_enum = ToolName(tool_name)
                except ValueError:
                    print(f"Warning: Unknown tool '{tool_name}', skipping step")
                    continue

                plan.append(PlanStep(
                    id=self.step_counter,
                    description=step_data['description'],
                    tool=tool_enum,
                    arguments=step_data.get('arguments', {})
                ))

            self.current_plan = plan
            return plan

        except Exception as e:
            print(f"Error creating plan with LLM: {e}")
            # Fallback to simple exploration plan
            return self._create_fallback_plan(user_request)

    def _build_planning_prompt(self, user_request: str, context: Optional[Dict] = None) -> str:
        """Build prompt for LLM planning with environment awareness.

        Args:
            user_request: User's request
            context: Additional context

        Returns:
            Formatted prompt
        """
        prompt = f"""Create a detailed execution plan for the following request:

REQUEST: {user_request}

IMPORTANT ENVIRONMENT CONSTRAINTS:
- Python 3 is ALREADY INSTALLED and available as 'python3' command
- DO NOT try to install Python or any packages
- DO NOT use 'sudo' commands (they are blocked)
- Use 'python3' instead of 'python' for running scripts
- Focus on creating and testing the code, not system setup

"""

        # Add context if available
        if context:
            if 'workspace_files' in context:
                prompt += f"Current workspace files: {context['workspace_files']}\n\n"
            if 'previous_results' in context:
                prompt += f"Previous results: {context['previous_results']}\n\n"

        prompt += """
Available tools:
- bash(command): Execute shell commands (use python3 for running Python)
- grep(pattern, path): Search for patterns in files
- read_file(path): Read file contents
- write_file(path, content): Write/create a file with content
- web_search(query): Search the web for information
- todo_create(task): Create a todo item
- todo_update(task_id, status): Update todo status
"""

        # Add MCP tools if available
        if self.mcp_manager and self.mcp_manager.available_tools:
            prompt += "\nMCP Tools (via Model Context Protocol):\n"
            for tool_name, tool in self.mcp_manager.available_tools.items():
                prompt += f"- mcp_tool(tool_name='{tool_name}', arguments={{...}}): {tool.description}\n"
            prompt += """
To use MCP tools, use the 'mcp_tool' tool with:
- tool_name: The full MCP tool name (e.g., 'filesystem:read_file')
- arguments: Dictionary of tool-specific arguments

"""

        prompt += """
PLANNING GUIDELINES:
1. Python 3 is available - use 'python3' to run scripts
2. Focus on CODE CREATION, not environment setup
3. Do NOT attempt to install anything
4. Keep plans simple and focused (3-5 steps max)
5. If something fails, move on - don't retry endlessly
6. CRITICAL: Do NOT use input() or any interactive prompts in scripts
   - Scripts run in non-interactive mode with no stdin
   - Use hardcoded values or command-line arguments instead
   - Example: Instead of input(), use sys.argv or default values

Return ONLY a valid JSON array with NO additional text or markdown.

Each step must be:
{
  "description": "What this step does",
  "tool": "tool_name",
  "arguments": {required tool arguments}
}

Example for creating and running a Python script (NON-INTERACTIVE):
[
  {
    "description": "Create fibonacci.py with implementation",
    "tool": "write_file",
    "arguments": {
      "path": "fibonacci.py",
      "content": "def fib(n):\\n    if n <= 1:\\n        return n\\n    return fib(n-1) + fib(n-2)\\n\\nif __name__ == '__main__':\\n    # Test with hardcoded value\\n    result = fib(10)\\n    print(f'Fibonacci(10) = {result}')"
    }
  },
  {
    "description": "Run the fibonacci script",
    "tool": "bash",
    "arguments": {"command": "python3 fibonacci.py"}
  }
]

IMPORTANT RULES:
- NO input() calls - scripts run non-interactively
- Use hardcoded test values or sys.argv
- Scripts should run without user interaction
- Do NOT include installation, sudo, or environment setup steps

Create a simple, focused plan that CREATES CODE and TESTS IT automatically.
"""

        return prompt

    def _create_fallback_plan(self, user_request: str) -> List[PlanStep]:
        """Create a simple fallback plan when LLM fails.

        Args:
            user_request: User's request

        Returns:
            Basic exploration plan
        """
        plan = [
            PlanStep(
                id=self._next_step_id(),
                description="List files in workspace to understand current state",
                tool=ToolName.BASH,
                arguments={'command': 'ls -la'}
            ),
            PlanStep(
                id=self._next_step_id(),
                description="Create todo for the request",
                tool=ToolName.TODO_CREATE,
                arguments={'task': user_request}
            )
        ]

        self.current_plan = plan
        return plan

    def _next_step_id(self) -> int:
        """Get next step ID."""
        self.step_counter += 1
        return self.step_counter

    def reflect_on_result(self, step: PlanStep, result: ToolResult) -> Optional[List[PlanStep]]:
        """Reflect on a step result and potentially adjust the plan using LLM.

        Args:
            step: The step that was executed
            result: The result of execution

        Returns:
            Additional steps to add to the plan, or None
        """
        # Only reflect on failures
        if result.success:
            return None

        # Track failed attempts to prevent infinite loops
        failure_key = f"{step.tool.value}:{step.arguments.get('command', step.arguments.get('path', ''))}"
        self.failed_attempts.append(failure_key)

        # Stop reflecting if we've failed too many times
        if len(self.failed_attempts) > 5:
            print("⚠️  Too many failures, stopping reflection to prevent infinite loop")
            return None

        # Don't try to fix certain types of failures
        if result.error and any(keyword in result.error.lower() for keyword in [
            'sudo', 'permission denied', 'command not found', 'exit code 127', 'exit code 126',
            'eoferror', 'requires user input', 'non-interactive'
        ]):
            print(f"⚠️  Skipping reflection for system-level error: {result.error}")
            # Create a simple diagnostic step instead
            return [PlanStep(
                id=self._next_step_id(),
                description=f"Note: Skipped failing step due to constraint: {result.error[:100]}",
                tool=ToolName.TODO_CREATE,
                arguments={'task': f"Manual intervention needed: {step.description}"}
            )]

        try:
            # Ask LLM how to fix the issue with better context
            prompt = f"""A step failed. Suggest a SIMPLE fix or skip it.

Failed Step:
- Description: {step.description}
- Tool: {step.tool.value}
- Arguments: {step.arguments}
- Error: {result.error}

IMPORTANT CONSTRAINTS:
- Python 3 is available as 'python3' command
- DO NOT suggest installing anything
- DO NOT use 'sudo'
- If this is a system/environment issue, create a todo instead

Suggest 0-2 alternative steps, or return empty array to skip.
Return JSON array only:
[
  {{"description": "Try alternative approach", "tool": "bash", "arguments": {{"command": "python3 script.py"}}}}
]

If the error is about missing Python or packages, return empty array [] to skip.
"""

            additional_steps_data = self.llm.generate_json(prompt, PLANNER_SYSTEM_PROMPT)

            # Limit to 2 additional steps
            additional_steps_data = additional_steps_data[:2] if additional_steps_data else []

            additional_steps = []
            for step_data in additional_steps_data:
                try:
                    tool_enum = ToolName(step_data['tool'])

                    # Skip if it's another sudo or installation attempt
                    args = step_data.get('arguments', {})
                    if 'command' in args:
                        cmd = args['command'].lower()
                        if 'sudo' in cmd or 'install' in cmd or 'apt-get' in cmd:
                            print(f"⚠️  Skipping suggested step with blocked command: {cmd}")
                            continue

                    additional_steps.append(PlanStep(
                        id=self._next_step_id(),
                        description=step_data['description'],
                        tool=tool_enum,
                        arguments=args
                    ))
                except (ValueError, KeyError) as e:
                    print(f"Warning: Invalid step in reflection: {e}")
                    continue

            return additional_steps if additional_steps else None

        except Exception as e:
            print(f"Error in reflection: {e}")
            return None

    def get_next_step(self) -> Optional[PlanStep]:
        """Get the next uncompleted step from the plan.

        Returns:
            Next step to execute, or None if plan is complete
        """
        for step in self.current_plan:
            if not step.completed:
                return step
        return None

    def mark_step_complete(self, step_id: int, result: ToolResult):
        """Mark a step as completed.

        Args:
            step_id: Step ID
            result: Execution result
        """
        for step in self.current_plan:
            if step.id == step_id:
                step.completed = True
                step.result = result
                break

    def is_plan_complete(self) -> bool:
        """Check if all steps in the plan are completed.

        Returns:
            True if plan is complete
        """
        return all(step.completed for step in self.current_plan)

    def get_plan_summary(self) -> str:
        """Get a summary of the current plan.

        Returns:
            Formatted plan summary
        """
        if not self.current_plan:
            return "No plan created yet"

        lines = ["Current Plan:", ""]
        for step in self.current_plan:
            status = "✓" if step.completed else "○"
            lines.append(f"{status} Step {step.id}: {step.description}")
            if step.tool:
                lines.append(f"   Tool: {step.tool.value}")

        completed = sum(1 for s in self.current_plan if s.completed)
        total = len(self.current_plan)
        lines.append(f"\nProgress: {completed}/{total} steps completed")

        return '\n'.join(lines)