"""LLM provider implementations for Claude Code.

Supports multiple LLM providers (Anthropic, OpenAI) with a unified interface.
"""

import os
import json
from typing import Optional, Dict, Any, List
from enum import Enum
from dataclasses import dataclass


class LLMProvider(str, Enum):
    """Available LLM providers."""
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    MOCK = "mock"  # For testing without API keys


@dataclass
class LLMConfig:
    """Configuration for LLM provider."""
    provider: LLMProvider
    model: str
    api_key: Optional[str] = None
    max_tokens: int = 2000
    temperature: float = 0.7

    @classmethod
    def from_env(cls, provider: LLMProvider) -> "LLMConfig":
        """Create config from environment variables."""
        if provider == LLMProvider.ANTHROPIC:
            return cls(
                provider=provider,
                model="claude-sonnet-4-20250514",
                api_key=os.getenv("ANTHROPIC_API_KEY"),
                max_tokens=4000
            )
        elif provider == LLMProvider.OPENAI:
            return cls(
                provider=provider,
                model="gpt-4",
                api_key=os.getenv("OPENAI_API_KEY"),
                max_tokens=2000
            )
        else:  # MOCK
            return cls(
                provider=provider,
                model="mock",
                api_key="mock-key"
            )


class BaseLLMProvider:
    """Base class for LLM providers."""

    def __init__(self, config: LLMConfig):
        """Initialize provider.

        Args:
            config: LLM configuration
        """
        self.config = config

    def generate(self, prompt: str, system_prompt: Optional[str] = None,
                 conversation_history: Optional[List[Dict]] = None) -> str:
        """Generate response from LLM.

        Args:
            prompt: User prompt
            system_prompt: System prompt (instructions)
            conversation_history: Optional conversation history in Anthropic format

        Returns:
            Generated text
        """
        raise NotImplementedError

    def generate_json(self, prompt: str, system_prompt: Optional[str] = None,
                      conversation_history: Optional[List[Dict]] = None) -> Any:
        """Generate and parse JSON response.

        Args:
            prompt: User prompt
            system_prompt: System prompt
            conversation_history: Optional conversation history

        Returns:
            Parsed JSON object
        """
        response = self.generate(prompt, system_prompt, conversation_history)

        # Clean up markdown code blocks if present
        if "```json" in response:
            response = response.split("```json")[1].split("```")[0]
        elif "```" in response:
            response = response.split("```")[1].split("```")[0]

        return json.loads(response.strip())


class AnthropicProvider(BaseLLMProvider):
    """Anthropic Claude provider."""

    def __init__(self, config: LLMConfig):
        """Initialize Anthropic provider."""
        super().__init__(config)

        try:
            import anthropic
            self.client = anthropic.Anthropic(api_key=config.api_key)
        except ImportError:
            raise ImportError(
                "anthropic package not installed. "
                "Install with: pip install anthropic"
            )
        except Exception as e:
            raise ValueError(f"Failed to initialize Anthropic client: {e}")

    def generate(self, prompt: str, system_prompt: Optional[str] = None,
                 conversation_history: Optional[List[Dict]] = None) -> str:
        """Generate response using Claude."""
        try:
            # Build messages list
            if conversation_history:
                # Use existing conversation history
                messages = conversation_history.copy()
                # Add current prompt
                messages.append({"role": "user", "content": prompt})
            else:
                # No history, just current prompt
                messages = [{"role": "user", "content": prompt}]

            kwargs = {
                "model": self.config.model,
                "max_tokens": self.config.max_tokens,
                "messages": messages
            }

            if system_prompt:
                kwargs["system"] = system_prompt

            response = self.client.messages.create(**kwargs)

            return response.content[0].text

        except Exception as e:
            raise RuntimeError(f"Anthropic API error: {e}")


class OpenAIProvider(BaseLLMProvider):
    """OpenAI GPT provider."""

    def __init__(self, config: LLMConfig):
        """Initialize OpenAI provider."""
        super().__init__(config)

        try:
            import openai
            self.client = openai.OpenAI(api_key=config.api_key)
        except ImportError:
            raise ImportError(
                "openai package not installed. "
                "Install with: pip install openai"
            )
        except Exception as e:
            raise ValueError(f"Failed to initialize OpenAI client: {e}")

    def generate(self, prompt: str, system_prompt: Optional[str] = None,
                 conversation_history: Optional[List[Dict]] = None) -> str:
        """Generate response using GPT."""
        try:
            messages = []

            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})

            # Add conversation history (convert from Anthropic to OpenAI format if needed)
            if conversation_history:
                for msg in conversation_history:
                    # OpenAI uses same format as Anthropic for basic messages
                    messages.append(msg)

            messages.append({"role": "user", "content": prompt})

            response = self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature
            )

            return response.choices[0].message.content

        except Exception as e:
            raise RuntimeError(f"OpenAI API error: {e}")


class MockProvider(BaseLLMProvider):
    """Mock provider for testing without API keys."""

    def generate(self, prompt: str, system_prompt: Optional[str] = None,
                 conversation_history: Optional[List[Dict]] = None) -> str:
        """Return mock response."""
        # Check what kind of request this is
        prompt_lower = prompt.lower()

        if "create a plan" in prompt_lower or "break down" in prompt_lower:
            # Return a simple plan
            return """[
  {
    "description": "List files in workspace",
    "tool": "bash",
    "arguments": {"command": "ls -la"}
  },
  {
    "description": "Create requested file",
    "tool": "todo_create",
    "arguments": {"task": "Complete the requested task"}
  }
]"""

        elif "generate code" in prompt_lower or "write" in prompt_lower:
            # Return simple code
            return """def hello():
    '''Simple function.'''
    print('Hello from mock LLM!')
    return True

if __name__ == '__main__':
    hello()
"""

        else:
            # Generic response
            return "This is a mock response. Please configure a real LLM provider (Anthropic or OpenAI) for actual functionality."


def create_llm_provider(
        provider: LLMProvider,
        api_key: Optional[str] = None,
        model: Optional[str] = None
) -> BaseLLMProvider:
    """Factory function to create LLM provider.

    Args:
        provider: Which provider to use
        api_key: API key (or None to use env var)
        model: Model name (or None to use default)

    Returns:
        Configured LLM provider

    Examples:
        # Use Anthropic with env var
        llm = create_llm_provider(LLMProvider.ANTHROPIC)

        # Use OpenAI with explicit key
        llm = create_llm_provider(
            LLMProvider.OPENAI,
            api_key="sk-...",
            model="gpt-4-turbo"
        )

        # Use mock for testing
        llm = create_llm_provider(LLMProvider.MOCK)
    """
    # Create config
    config = LLMConfig.from_env(provider)

    # Override with explicit values if provided
    if api_key:
        config.api_key = api_key
    if model:
        config.model = model

    # Create provider
    if provider == LLMProvider.ANTHROPIC:
        return AnthropicProvider(config)
    elif provider == LLMProvider.OPENAI:
        return OpenAIProvider(config)
    else:  # MOCK
        return MockProvider(config)