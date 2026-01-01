"""Anthropic-style conversation memory using native message history."""

from typing import List, Dict, Optional, Any
from datetime import datetime
import json
from pathlib import Path


class ConversationMemory:
    """Maintains conversation history in Anthropic's message format.

    This uses Claude's native conversation context instead of structured tracking.
    The entire conversation history is sent to Claude with each request, allowing
    Claude to naturally understand context, references, and multi-turn interactions.
    """

    def __init__(self, max_messages: int = 50):
        """Initialize conversation memory.

        Args:
            max_messages: Maximum number of messages to keep (user + assistant pairs)
        """
        self.messages: List[Dict[str, Any]] = []
        self.max_messages = max_messages
        self.session_start = datetime.now()
        self.metadata = {
            "files_created": [],
            "files_modified": [],
            "total_turns": 0
        }

    def add_user_message(self, content: str):
        """Add a user message to conversation history.

        Args:
            content: User's message content
        """
        self.messages.append({
            "role": "user",
            "content": content
        })
        self.metadata["total_turns"] += 1
        self._trim_if_needed()

    def add_assistant_message(self, content: str, tool_uses: Optional[List[Dict]] = None):
        """Add an assistant message to conversation history.

        Args:
            content: Assistant's text response
            tool_uses: Optional list of tool uses (for Claude's tool calling format)
        """
        # If using tool calling, format appropriately
        if tool_uses:
            message_content = []
            if content:
                message_content.append({
                    "type": "text",
                    "text": content
                })
            message_content.extend(tool_uses)

            self.messages.append({
                "role": "assistant",
                "content": message_content
            })
        else:
            # Simple text response
            self.messages.append({
                "role": "assistant",
                "content": content
            })

        self._trim_if_needed()

    def add_tool_result(self, tool_use_id: str, content: str, is_error: bool = False):
        """Add a tool result message (user role in Claude's format).

        Args:
            tool_use_id: ID of the tool use this is responding to
            content: Result content
            is_error: Whether this is an error result
        """
        self.messages.append({
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": tool_use_id,
                    "content": content,
                    "is_error": is_error
                }
            ]
        })
        self._trim_if_needed()

    def add_execution_summary(self, request: str, plan_summary: str,
                              files_created: List[str] = None,
                              files_modified: List[str] = None,
                              success: bool = True):
        """Add a summary of an execution to the conversation.

        This creates a natural language summary that Claude can understand.

        Args:
            request: Original user request
            plan_summary: Summary of what was executed
            files_created: List of files created
            files_modified: List of files modified
            success: Whether execution was successful
        """
        # Track metadata
        if files_created:
            self.metadata["files_created"].extend(files_created)
        if files_modified:
            self.metadata["files_modified"].extend(files_modified)

        # Create natural language summary
        summary_parts = []
        summary_parts.append(f"Request: {request}")
        summary_parts.append(f"\nExecution: {plan_summary}")

        if files_created:
            summary_parts.append(f"\nFiles created: {', '.join(files_created)}")
        if files_modified:
            summary_parts.append(f"\nFiles modified: {', '.join(files_modified)}")

        summary_parts.append(f"\nStatus: {'✓ Completed successfully' if success else '✗ Failed'}")

        # Add as user message (context for Claude)
        summary = "\n".join(summary_parts)

        # Add a short assistant acknowledgment
        self.add_user_message(summary)
        self.add_assistant_message(
            "Understood. I'll use this context for follow-up requests." if success else
            "I see there were issues. I'll keep this in mind."
        )

    def get_messages(self) -> List[Dict[str, Any]]:
        """Get all messages for API call.

        Returns:
            List of messages in Anthropic's format
        """
        return self.messages.copy()

    def get_recent_messages(self, count: int = 10) -> List[Dict[str, Any]]:
        """Get recent messages.

        Args:
            count: Number of recent messages to get

        Returns:
            List of recent messages
        """
        return self.messages[-count:] if self.messages else []

    def clear(self):
        """Clear conversation history and start fresh."""
        self.messages.clear()
        self.metadata = {
            "files_created": [],
            "files_modified": [],
            "total_turns": 0
        }
        self.session_start = datetime.now()

    def _trim_if_needed(self):
        """Trim conversation if it exceeds max_messages."""
        if len(self.messages) > self.max_messages:
            # Keep the most recent messages
            # Always keep pairs (user + assistant) together
            excess = len(self.messages) - self.max_messages
            # Remove from the beginning, but keep even number for pairs
            if excess % 2 == 1:
                excess += 1
            self.messages = self.messages[excess:]

    def get_statistics(self) -> Dict[str, Any]:
        """Get conversation statistics.

        Returns:
            Dictionary of statistics
        """
        user_messages = sum(1 for m in self.messages if m["role"] == "user")
        assistant_messages = sum(1 for m in self.messages if m["role"] == "assistant")

        return {
            "total_messages": len(self.messages),
            "user_messages": user_messages,
            "assistant_messages": assistant_messages,
            "total_turns": self.metadata["total_turns"],
            "files_created": len(self.metadata["files_created"]),
            "files_modified": len(self.metadata["files_modified"]),
            "session_duration": (datetime.now() - self.session_start).total_seconds(),
            "working_files": list(set(self.metadata["files_created"] + self.metadata["files_modified"]))
        }

    def get_summary(self) -> str:
        """Get a human-readable summary of the conversation.

        Returns:
            Formatted summary string
        """
        stats = self.get_statistics()

        summary = f"""Conversation Summary
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Session started: {self.session_start.strftime('%Y-%m-%d %H:%M:%S')}
Duration: {stats['session_duration']:.0f} seconds

Messages: {stats['total_messages']} total
  - User: {stats['user_messages']}
  - Assistant: {stats['assistant_messages']}

Turns: {stats['total_turns']}

Files:
  - Created: {stats['files_created']}
  - Modified: {stats['files_modified']}
"""

        if stats['working_files']:
            summary += f"\nWorking files: {', '.join(stats['working_files'][:5])}"
            if len(stats['working_files']) > 5:
                summary += f" ... and {len(stats['working_files']) - 5} more"

        return summary

    def export_history(self, filepath: str):
        """Export conversation history to JSON.

        Args:
            filepath: Path to save history
        """
        history = {
            "session_start": self.session_start.isoformat(),
            "messages": self.messages,
            "metadata": self.metadata,
            "statistics": self.get_statistics()
        }

        with open(filepath, 'w') as f:
            json.dump(history, f, indent=2)

    def import_history(self, filepath: str):
        """Import conversation history from JSON.

        Args:
            filepath: Path to history file
        """
        with open(filepath, 'r') as f:
            history = json.load(f)

        self.messages = history["messages"]
        self.metadata = history.get("metadata", {
            "files_created": [],
            "files_modified": [],
            "total_turns": 0
        })
        self.session_start = datetime.fromisoformat(history["session_start"])

    def estimate_tokens(self) -> int:
        """Rough estimate of tokens in conversation.

        This is a rough estimate: ~4 characters per token.

        Returns:
            Estimated token count
        """
        total_chars = 0
        for message in self.messages:
            content = message.get("content", "")
            if isinstance(content, str):
                total_chars += len(content)
            elif isinstance(content, list):
                for item in content:
                    if isinstance(item, dict):
                        if "text" in item:
                            total_chars += len(item["text"])
                        elif "content" in item:
                            total_chars += len(str(item["content"]))

        return total_chars // 4  # Rough estimate

    def should_trim(self, max_tokens: int = 150000) -> bool:
        """Check if conversation should be trimmed based on token estimate.

        Args:
            max_tokens: Maximum tokens to allow (default 150K, safe for 200K context)

        Returns:
            True if conversation should be trimmed
        """
        return self.estimate_tokens() > max_tokens

    def smart_trim(self, target_tokens: int = 100000):
        """Intelligently trim conversation to target token count.

        Keeps recent messages and important context.

        Args:
            target_tokens: Target token count after trimming
        """
        current_tokens = self.estimate_tokens()

        if current_tokens <= target_tokens:
            return  # No trimming needed

        # Calculate how many messages to remove
        avg_tokens_per_message = current_tokens / len(self.messages) if self.messages else 0
        messages_to_remove = int((current_tokens - target_tokens) / avg_tokens_per_message)

        # Always remove pairs (user + assistant)
        if messages_to_remove % 2 == 1:
            messages_to_remove += 1

        # Keep at least the last 10 messages
        messages_to_keep = max(10, len(self.messages) - messages_to_remove)

        # Trim from the beginning
        self.messages = self.messages[-messages_to_keep:]