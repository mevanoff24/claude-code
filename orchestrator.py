"""Main orchestrator for Claude Code with LLM support."""

import time
from typing import Optional
from .agents import PlanningAgent, ExecutionAgent
from .ui import TerminalUI, ProgressIndicator
from .core_types import PlanStep, ToolResult
from .skills import get_skill_manager
from .llm_providers import LLMProvider, BaseLLMProvider, create_llm_provider
from .conversation_memory import ConversationMemory
from .mcp_integration import MCPManager, MCPServer, COMMON_MCP_SERVERS
import asyncio


class ClaudeCode:
    """Main orchestrator for the coding assistant with LLM integration."""

    def __init__(
            self,
            workspace_dir: str = "/tmp/claude_code_workspace",
            max_iterations: int = 20,
            verbose: bool = True,
            enable_skills: bool = True,
            llm_provider: LLMProvider = LLMProvider.MOCK,
            llm_api_key: Optional[str] = None,
            llm_model: Optional[str] = None,
            enable_memory: bool = True,
            max_memory_messages: int = 50,
            enable_mcp: bool = False,
            mcp_servers: Optional[dict] = None
    ):
        """Initialize Claude Code.

        Args:
            workspace_dir: Working directory for code operations
            max_iterations: Maximum number of execution steps
            verbose: Show detailed output
            enable_skills: Enable skill system for enhanced capabilities
            llm_provider: Which LLM provider to use (anthropic, openai, mock)
            llm_api_key: API key for LLM (or None to use environment variable)
            llm_model: Specific model to use (or None for default)
            enable_memory: Enable conversation memory for multi-turn context
            max_memory_messages: Maximum messages to keep in memory
            enable_mcp: Enable MCP (Model Context Protocol) server support
            mcp_servers: Dictionary of MCP server configurations

        Examples:
            # Basic usage
            assistant = ClaudeCode(llm_provider=LLMProvider.ANTHROPIC)

            # With MCP enabled
            assistant = ClaudeCode(
                llm_provider=LLMProvider.ANTHROPIC,
                enable_mcp=True,
                mcp_servers={
                    "filesystem": {
                        "command": "npx",
                        "args": ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"],
                        "enabled": True
                    }
                }
            )
        """
        self.workspace_dir = workspace_dir
        self.max_iterations = max_iterations
        self.enable_skills = enable_skills
        self.llm_provider_type = llm_provider
        self.enable_memory = enable_memory
        self.enable_mcp = enable_mcp

        # Initialize conversation memory
        if enable_memory:
            self.memory = ConversationMemory(max_messages=max_memory_messages)
            print(f"✓ Conversation memory enabled (max {max_memory_messages} messages)")
        else:
            self.memory = None

        # Initialize MCP
        self.mcp_manager = None
        if enable_mcp:
            self.mcp_manager = MCPManager()

            # Register servers
            if mcp_servers:
                self.mcp_manager.register_servers_from_config(mcp_servers)
            else:
                # Register common servers (disabled by default)
                self.mcp_manager.register_servers_from_config(COMMON_MCP_SERVERS)

            print(f"✓ MCP support enabled ({len(self.mcp_manager.servers)} servers registered)")

        # Initialize LLM
        try:
            self.llm = create_llm_provider(llm_provider, llm_api_key, llm_model)
            if llm_provider != LLMProvider.MOCK:
                print(f"✓ Initialized {llm_provider.value} LLM provider")
        except Exception as e:
            print(f"⚠️  Warning: Could not initialize {llm_provider.value} provider: {e}")
            print("   Falling back to MOCK provider (limited functionality)")
            self.llm = create_llm_provider(LLMProvider.MOCK)
            self.llm_provider_type = LLMProvider.MOCK

        # Initialize components with LLM
        self.planner = PlanningAgent(
            workspace_dir=workspace_dir,
            llm_provider=self.llm,
            mcp_manager=self.mcp_manager  # ← Pass MCP manager
        )
        self.executor = ExecutionAgent(
            workspace_dir=workspace_dir,
            mcp_manager=self.mcp_manager  # ← Pass MCP manager
        )
        self.ui = TerminalUI(verbose=verbose)

        # Initialize skills
        self.skill_manager = get_skill_manager() if enable_skills else None

        # State
        self.iteration_count = 0

    def set_llm_provider(
            self,
            provider: LLMProvider,
            api_key: Optional[str] = None,
            model: Optional[str] = None
    ):
        """Change the LLM provider dynamically.

        Args:
            provider: New provider to use
            api_key: API key (optional)
            model: Model name (optional)

        Example:
            assistant = ClaudeCode()

            # Switch to Anthropic for complex task
            assistant.set_llm_provider(LLMProvider.ANTHROPIC)
            assistant.run("create complex data pipeline")

            # Switch to OpenAI for code generation
            assistant.set_llm_provider(LLMProvider.OPENAI)
            assistant.run("generate API client")
        """
        try:
            self.llm = create_llm_provider(provider, api_key, model)
            self.planner.llm = self.llm
            self.llm_provider_type = provider
            print(f"✓ Switched to {provider.value} provider")
        except Exception as e:
            print(f"✗ Failed to switch provider: {e}")

    def run(self, user_request: str, override_provider: Optional[LLMProvider] = None) -> bool:
        """Execute a user request.

        This implements the Plan → Act → Observe → Reflect loop.

        Args:
            user_request: The user's coding request
            override_provider: Temporarily use a different provider for this request

        Returns:
            True if completed successfully

        Example:
            # Use default provider
            assistant.run("create hello.py")

            # Override for this specific request
            assistant.run(
                "create complex ML pipeline",
                override_provider=LLMProvider.ANTHROPIC
            )
        """
        # Temporarily switch provider if requested
        original_llm = None
        if override_provider and override_provider != self.llm_provider_type:
            original_llm = self.llm
            try:
                self.llm = create_llm_provider(override_provider)
                self.planner.llm = self.llm
                print(f"Using {override_provider.value} for this request")
            except Exception as e:
                print(f"Warning: Could not switch to {override_provider.value}: {e}")
                override_provider = None

        try:
            # Add user message to conversation memory
            if self.memory:
                self.memory.add_user_message(user_request)

            self.ui.print_header(f"Claude Code: {user_request}")

            # Show current LLM provider
            if self.llm_provider_type != LLMProvider.MOCK:
                self.ui.print_info(f"LLM Provider: {self.llm_provider_type.value}")

            # Show conversation context if using memory
            if self.memory and len(self.memory.messages) > 2:
                stats = self.memory.get_statistics()
                self.ui.print_info(
                    f"💾 Conversation: Turn {stats['total_turns']} ({stats['total_messages']} messages, ~{self.memory.estimate_tokens()} tokens)")

            # Detect and apply relevant skills
            active_skills = []
            if self.enable_skills and self.skill_manager:
                # Use semantic routing if we have a real LLM, keyword fallback for MOCK
                if self.llm_provider_type != LLMProvider.MOCK:
                    # LLM-based semantic routing
                    active_skills = self.skill_manager.detect_skills_semantic(
                        user_request,
                        self.llm
                    )
                else:
                    # Keyword-based fallback for Mock provider
                    active_skills = self.skill_manager.detect_relevant_skills(user_request)

                if active_skills:
                    skill_names = [s.metadata.name for s in active_skills]
                    self.ui.print_info(f"Active skills: {', '.join(skill_names)}")

            # PLAN: Create execution plan
            self.ui.print_info("Creating execution plan...")

            # Get conversation history for context
            conversation_history = self.memory.get_messages() if self.memory else None

            # Pass conversation history to planner
            plan = self.planner.create_plan(
                user_request,
                conversation_history=conversation_history
            )

            if not plan:
                self.ui.print_error("Failed to create plan")
                return False

            # Show the plan
            self.ui.print_plan_summary(self.planner.get_plan_summary())

            # Initialize progress
            progress = ProgressIndicator(len(plan), "Executing plan")

            # ACT & OBSERVE & REFLECT: Execute steps
            while not self.planner.is_plan_complete():
                # Check iteration limit
                self.iteration_count += 1
                if self.iteration_count > self.max_iterations:
                    self.ui.print_error(f"Exceeded maximum iterations ({self.max_iterations})")
                    return False

                # Get next step
                step = self.planner.get_next_step()
                if step is None:
                    break

                # ACT: Execute the step
                self.ui.print_step_start(step)
                result = self.executor.execute_step(step)

                # OBSERVE: Interpret results
                interpretation = self.executor.interpret_result(step, result)
                self.ui.print_step_result(step, result, interpretation)

                # Mark step complete
                self.planner.mark_step_complete(step.id, result)
                progress.update()

                # REFLECT: Should we adjust the plan?
                additional_steps = self.planner.reflect_on_result(step, result)
                if additional_steps:
                    self.ui.print_info(f"Adding {len(additional_steps)} additional steps to plan")
                    self.planner.current_plan.extend(additional_steps)
                    progress.total += len(additional_steps)

                # Brief pause for readability
                time.sleep(0.1)

            # Check if we completed successfully
            success = self.planner.is_plan_complete()

            if success:
                self.ui.print_completion(True, "All steps completed successfully!")
            else:
                self.ui.print_completion(False, "Execution incomplete")

            # Record execution in conversation memory
            if self.memory:
                files_created = self._extract_files_from_plan(plan, created=True)
                files_modified = self._extract_files_from_plan(plan, created=False)

                self.memory.add_execution_summary(
                    request=user_request,
                    plan_summary=f"Completed {len([s for s in plan if s.completed])} of {len(plan)} steps",
                    files_created=files_created,
                    files_modified=files_modified,
                    success=success
                )

            return success

        finally:
            # Restore original provider if we switched
            if original_llm:
                self.llm = original_llm
                self.planner.llm = original_llm

    def list_skills(self):
        """List all available skills."""
        if not self.enable_skills or not self.skill_manager:
            self.ui.print_info("Skills are disabled")
            return

        self.ui.print_header("Available Skills")
        summary = self.skill_manager.get_skill_summary()
        print(summary)

    def show_skill(self, skill_name: str):
        """Show detailed information about a skill.

        Args:
            skill_name: Name of skill to show
        """
        if not self.enable_skills or not self.skill_manager:
            self.ui.print_info("Skills are disabled")
            return

        skill = self.skill_manager.get_skill(skill_name)
        if not skill:
            self.ui.print_error(f"Skill not found: {skill_name}")
            return

        self.ui.print_header(f"Skill: {skill.metadata.name}")
        print(skill.get_prompt_context())

    def _extract_files_from_plan(self, plan, created=True):
        """Extract files created or modified from plan.

        Args:
            plan: List of plan steps
            created: If True, extract created files; if False, extract modified files

        Returns:
            List of file paths
        """
        from .core_types import ToolName

        files = []
        for step in plan:
            if not step.result or not step.result.success:
                continue

            if step.tool == ToolName.WRITE_FILE:
                path = step.arguments.get('path')
                if path:
                    # For simplicity, treat all write_file as creates
                    if created:
                        files.append(path)

        return files

    def show_memory_stats(self):
        """Display conversation memory statistics."""
        if not self.memory:
            print("❌ Conversation memory is disabled")
            return

        print(self.memory.get_summary())

    def clear_memory(self):
        """Clear conversation memory."""
        if not self.memory:
            print("❌ Conversation memory is disabled")
            return

        self.memory.clear()
        print("🗑️  Conversation memory cleared")

    def export_conversation(self, filepath: str):
        """Export conversation history to file.

        Args:
            filepath: Path to save conversation history
        """
        if not self.memory:
            print("❌ Conversation memory is disabled")
            return

        self.memory.export_history(filepath)
        print(f"📁 Conversation exported to {filepath}")

    def import_conversation(self, filepath: str):
        """Import conversation history from file.

        Args:
            filepath: Path to conversation history file
        """
        if not self.memory:
            print("❌ Conversation memory is disabled")
            return

        self.memory.import_history(filepath)
        print(f"📁 Conversation imported from {filepath}")

    async def start_mcp_server(self, server_name: str) -> bool:
        """Start an MCP server.

        Args:
            server_name: Name of MCP server to start

        Returns:
            True if started successfully
        """
        if not self.mcp_manager:
            print("❌ MCP is disabled")
            return False

        return await self.mcp_manager.start_server(server_name)

    async def stop_mcp_server(self, server_name: str):
        """Stop an MCP server.

        Args:
            server_name: Name of MCP server to stop
        """
        if not self.mcp_manager:
            print("❌ MCP is disabled")
            return

        await self.mcp_manager.stop_server(server_name)

    def list_mcp_servers(self):
        """List all registered MCP servers."""
        if not self.mcp_manager:
            print("❌ MCP is disabled")
            return

        print("\nRegistered MCP Servers:")
        print("=" * 60)

        for name, server in self.mcp_manager.servers.items():
            status = "✓ Enabled" if server.enabled else "✗ Disabled"
            running = "🟢 Running" if name in self.mcp_manager.server_processes else "⚪ Stopped"

            print(f"\n{name} [{status}] [{running}]")
            if server.description:
                print(f"  {server.description}")
            print(f"  Command: {server.command} {' '.join(server.args)}")

    def list_mcp_tools(self):
        """List all available MCP tools."""
        if not self.mcp_manager:
            print("❌ MCP is disabled")
            return

        print(self.mcp_manager.get_tool_summary())

    def interactive_mode(self):
        """Run in interactive mode, accepting multiple requests."""
        self.ui.print_header("Claude Code - Interactive Mode")
        self.ui.print_info("Enter your coding requests (type 'exit' to quit)")
        self.ui.print_info("Special commands: 'skills' (list), 'skill <name>' (details)")
        self.ui.print_info(f"Current LLM: {self.llm_provider_type.value}\n")

        while True:
            try:
                # Get user request
                print("\n" + "─" * 60)
                user_request = input("Request: ").strip()

                if not user_request:
                    continue

                if user_request.lower() in ['exit', 'quit', 'q']:
                    self.ui.print_info("Goodbye!")
                    break

                # Handle special commands
                if user_request.lower() == 'skills':
                    self.list_skills()
                    continue

                if user_request.lower().startswith('skill '):
                    skill_name = user_request[6:].strip()
                    self.show_skill(skill_name)
                    continue

                if user_request.lower().startswith('provider '):
                    provider_name = user_request[9:].strip()
                    try:
                        provider = LLMProvider(provider_name)
                        self.set_llm_provider(provider)
                    except ValueError:
                        print(f"Unknown provider: {provider_name}")
                        print(f"Available: {[p.value for p in LLMProvider]}")
                    continue

                # Execute request
                self.run(user_request)

                # Reset for next request
                self.iteration_count = 0

            except KeyboardInterrupt:
                print("\n")
                self.ui.print_info("Interrupted. Type 'exit' to quit.")
            except EOFError:
                print("\n")
                self.ui.print_info("Goodbye!")
                break


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Claude Code - AI Coding Assistant")
    parser.add_argument(
        'request',
        nargs='*',
        help='Coding request (if not provided, enters interactive mode)'
    )
    parser.add_argument(
        '--workspace',
        default='/tmp/claude_code_workspace',
        help='Workspace directory (default: /tmp/claude_code_workspace)'
    )
    parser.add_argument(
        '--max-iterations',
        type=int,
        default=20,
        help='Maximum number of execution steps (default: 20)'
    )
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Reduce output verbosity'
    )
    parser.add_argument(
        '--provider',
        choices=['anthropic', 'openai', 'mock'],
        default='mock',
        help='LLM provider to use (default: mock)'
    )
    parser.add_argument(
        '--api-key',
        help='API key for LLM provider'
    )
    parser.add_argument(
        '--model',
        help='Specific model to use'
    )

    args = parser.parse_args()

    # Create orchestrator
    claude_code = ClaudeCode(
        workspace_dir=args.workspace,
        max_iterations=args.max_iterations,
        verbose=not args.quiet,
        llm_provider=LLMProvider(args.provider),
        llm_api_key=args.api_key,
        llm_model=args.model
    )

    # Run in appropriate mode
    if args.request:
        # Single request mode
        request = ' '.join(args.request)
        claude_code.run(request)
    else:
        # Interactive mode
        claude_code.interactive_mode()


if __name__ == '__main__':
    main()