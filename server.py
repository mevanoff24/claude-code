"""FastAPI backend for Claude Code with WebSocket support for streaming."""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import asyncio
import json
import sys
import os
from datetime import datetime
from pathlib import Path

# Add parent directory to path so we can import claude_code
sys.path.insert(0, str(Path(__file__).parent.parent))

from claude_code import ClaudeCode
from claude_code.llm_providers import LLMProvider
from claude_code.core_types import PlanStep, ToolResult

app = FastAPI(title="Claude Code API", version="1.0.0")

# CORS middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Active WebSocket connections
active_connections: List[WebSocket] = []

# Global assistant instance (with persistent memory!)
assistant: Optional[ClaudeCode] = None


class ExecuteRequest(BaseModel):
    """Request to execute a task."""
    request: str
    provider: str = "mock"
    api_key: Optional[str] = None
    model: Optional[str] = None
    workspace: str = "/tmp/claude_code_workspace"
    max_iterations: int = 20


class ProviderConfig(BaseModel):
    """Configuration for LLM provider."""
    provider: str
    api_key: Optional[str] = None
    model: Optional[str] = None


class StatusResponse(BaseModel):
    """Status response."""
    status: str
    provider: str
    workspace: str
    skills_enabled: bool


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Claude Code API",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/status", response_model=StatusResponse)
async def get_status():
    """Get current status."""
    global assistant

    if assistant is None:
        assistant = ClaudeCode(llm_provider=LLMProvider.MOCK)

    return StatusResponse(
        status="ready",
        provider=assistant.llm_provider_type.value,
        workspace=assistant.workspace_dir,
        skills_enabled=assistant.enable_skills
    )


@app.post("/configure")
async def configure_provider(config: ProviderConfig):
    """Configure LLM provider."""
    global assistant

    try:
        provider_enum = LLMProvider(config.provider)

        if assistant is None:
            assistant = ClaudeCode(
                llm_provider=provider_enum,
                llm_api_key=config.api_key,
                llm_model=config.model
            )
        else:
            assistant.set_llm_provider(
                provider_enum,
                api_key=config.api_key,
                model=config.model
            )

        return {
            "status": "success",
            "provider": config.provider,
            "message": f"Configured {config.provider} provider"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/providers")
async def list_providers():
    """List available LLM providers."""
    return {
        "providers": [
            {
                "id": "mock",
                "name": "Mock Provider",
                "description": "Testing without API keys",
                "requires_api_key": False
            },
            {
                "id": "anthropic",
                "name": "Anthropic Claude",
                "description": "Claude Sonnet, Opus, Haiku",
                "requires_api_key": True,
                "models": [
                    "claude-sonnet-4-20250514",
                    "claude-opus-4",
                    "claude-haiku-4-5-20251001"
                ]
            },
            {
                "id": "openai",
                "name": "OpenAI GPT",
                "description": "GPT-4, GPT-4 Turbo, GPT-3.5",
                "requires_api_key": True,
                "models": [
                    "gpt-4",
                    "gpt-4-turbo",
                    "gpt-3.5-turbo"
                ]
            }
        ]
    }


@app.get("/skills")
async def list_skills():
    """List available skills."""
    global assistant

    if assistant is None or not assistant.enable_skills:
        return {"skills": []}

    skills = assistant.skill_manager.list_skills()

    return {
        "skills": [
            {
                "name": skill.metadata.name,
                "description": skill.metadata.description,
                "category": skill.metadata.category.value,
                "tags": skill.metadata.tags
            }
            for skill in skills
        ]
    }


@app.get("/memory/stats")
async def get_memory_stats():
    """Get conversation memory statistics."""
    global assistant

    if assistant is None or not assistant.memory:
        return {
            "enabled": False,
            "message": "Conversation memory is disabled"
        }

    stats = assistant.memory.get_statistics()

    return {
        "enabled": True,
        "stats": stats,
        "summary": assistant.memory.get_summary()
    }


@app.get("/memory/messages")
async def get_memory_messages():
    """Get conversation history."""
    global assistant

    if assistant is None or not assistant.memory:
        return {"enabled": False, "messages": []}

    return {
        "enabled": True,
        "messages": assistant.memory.get_messages()
    }


@app.post("/memory/clear")
async def clear_memory():
    """Clear conversation memory."""
    global assistant

    if assistant is None or not assistant.memory:
        raise HTTPException(status_code=400, detail="Memory is disabled")

    assistant.memory.clear()

    return {
        "status": "success",
        "message": "Conversation memory cleared"
    }


@app.get("/memory/export")
async def export_memory():
    """Export conversation history."""
    global assistant

    if assistant is None or not assistant.memory:
        raise HTTPException(status_code=400, detail="Memory is disabled")

    # Return the conversation data as JSON
    return {
        "session_start": assistant.memory.session_start.isoformat(),
        "messages": assistant.memory.messages,
        "metadata": assistant.memory.metadata,
        "statistics": assistant.memory.get_statistics()
    }


class StreamingExecutor:
    """Execute tasks with streaming updates via WebSocket."""

    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
        self.assistant = assistant

    async def send_message(self, message_type: str, data: Any):
        """Send a message to the WebSocket."""
        await self.websocket.send_json({
            "type": message_type,
            "data": data,
            "timestamp": datetime.now().isoformat()
        })

    async def execute(self, request: ExecuteRequest):
        """Execute request with streaming updates."""
        try:
            # Initialize assistant ONCE (keeps memory across requests!)
            if self.assistant is None:
                provider_enum = LLMProvider(request.provider)
                self.assistant = ClaudeCode(
                    workspace_dir=request.workspace,
                    max_iterations=request.max_iterations,
                    llm_provider=provider_enum,
                    llm_api_key=request.api_key,
                    llm_model=request.model,
                    enable_memory=True  # ← Enable conversation memory!
                )

            # Send conversation context if available
            if self.assistant.memory and len(self.assistant.memory.messages) > 0:
                stats = self.assistant.memory.get_statistics()
                await self.send_message("context", {
                    "turn": stats['total_turns'],
                    "messages": stats['total_messages'],
                    "tokens": self.assistant.memory.estimate_tokens(),
                    "working_files": stats['working_files']
                })
                await asyncio.sleep(0.01)

            # Send start message
            await self.send_message("start", {
                "request": request.request,
                "provider": request.provider
            })
            await asyncio.sleep(0.01)  # Allow message to send

            # Detect skills - use semantic routing if real LLM, keyword fallback for Mock
            if self.assistant.enable_skills and self.assistant.skill_manager:
                provider_type = LLMProvider(request.provider)

                if provider_type != LLMProvider.MOCK:
                    # Run semantic skill detection in thread pool
                    loop = asyncio.get_event_loop()
                    skills = await loop.run_in_executor(
                        None,
                        self.assistant.skill_manager.detect_skills_semantic,
                        request.request,
                        self.assistant.llm
                    )
                else:
                    # Keyword fallback for Mock
                    skills = self.assistant.skill_manager.detect_relevant_skills(request.request)

                if skills:
                    await self.send_message("skills_detected", {
                        "skills": [s.metadata.name for s in skills]
                    })
                    await asyncio.sleep(0.01)

            # Create plan - run in thread pool to not block
            await self.send_message("planning", {"status": "creating plan"})
            await asyncio.sleep(0.01)

            # Get conversation history for context
            conversation_history = self.assistant.memory.get_messages() if self.assistant.memory else None

            loop = asyncio.get_event_loop()
            plan = await loop.run_in_executor(
                None,
                self.assistant.planner.create_plan,
                request.request,
                None,  # context (optional dict)
                conversation_history  # ← Pass conversation history!
            )

            await self.send_message("plan_created", {
                "steps": [
                    {
                        "id": step.id,
                        "description": step.description,
                        "tool": step.tool.value
                    }
                    for step in plan
                ]
            })
            await asyncio.sleep(0.01)

            # Execute steps - stream each one
            for step in plan:
                # Send step start immediately
                await self.send_message("step_start", {
                    "id": step.id,
                    "description": step.description,
                    "tool": step.tool.value,
                    "arguments": step.arguments
                })
                await asyncio.sleep(0.01)

                # Execute in thread pool
                result = await loop.run_in_executor(
                    None,
                    self.assistant.executor.execute_step,
                    step
                )

                # Mark complete
                self.assistant.planner.mark_step_complete(step.id, result)

                # Prepare step complete data
                step_data = {
                    "id": step.id,
                    "success": result.success,
                    "output": result.output,
                    "error": result.error
                }

                # If this was a file write, include the file contents
                if step.tool.value == "write_file" and result.success:
                    filepath = step.arguments.get('path')
                    content = step.arguments.get('content')
                    if filepath and content:
                        step_data["file"] = {
                            "path": filepath,
                            "content": content,
                            "size": len(content)
                        }

                # Send result immediately
                await self.send_message("step_complete", step_data)
                await asyncio.sleep(0.01)

                # Reflect on failures
                if not result.success:
                    additional_steps = await loop.run_in_executor(
                        None,
                        self.assistant.planner.reflect_on_result,
                        step,
                        result
                    )

                    if additional_steps:
                        plan.extend(additional_steps)
                        await self.send_message("plan_updated", {
                            "added_steps": len(additional_steps),
                            "new_steps": [
                                {
                                    "id": s.id,
                                    "description": s.description,
                                    "tool": s.tool.value
                                }
                                for s in additional_steps
                            ]
                        })
                        await asyncio.sleep(0.01)

                # Progress update
                completed = sum(1 for s in plan if s.completed)
                await self.send_message("progress", {
                    "completed": completed,
                    "total": len(plan),
                    "percentage": int((completed / len(plan)) * 100)
                })
                await asyncio.sleep(0.01)

            # Send completion
            success = self.assistant.planner.is_plan_complete()

            # Collect all files created during execution
            files_created = []
            for step in plan:
                if step.tool.value == "write_file" and step.result and step.result.success:
                    filepath = step.arguments.get('path')
                    content = step.arguments.get('content')
                    if filepath:
                        files_created.append({
                            "path": filepath,
                            "content": content,
                            "size": len(content) if content else 0
                        })

            await self.send_message("complete", {
                "success": success,
                "message": "All steps completed" if success else "Execution incomplete",
                "files_created": files_created,
                "total_steps": len(plan),
                "completed_steps": sum(1 for s in plan if s.completed)
            })

        except Exception as e:
            await self.send_message("error", {
                "error": str(e),
                "type": type(e).__name__
            })


@app.websocket("/ws/execute")
async def websocket_execute(websocket: WebSocket):
    """WebSocket endpoint for streaming execution."""
    await websocket.accept()
    active_connections.append(websocket)

    try:
        # Wait for request
        data = await websocket.receive_json()
        request = ExecuteRequest(**data)

        # Execute with streaming
        executor = StreamingExecutor(websocket)
        await executor.execute(request)

    except WebSocketDisconnect:
        print("WebSocket disconnected")
    except Exception as e:
        await websocket.send_json({
            "type": "error",
            "data": {"error": str(e)},
            "timestamp": datetime.now().isoformat()
        })
    finally:
        if websocket in active_connections:
            active_connections.remove(websocket)


@app.post("/execute")
async def execute_request(request: ExecuteRequest):
    """Execute a request (non-streaming)."""
    global assistant

    try:
        # Initialize if needed
        if assistant is None:
            provider_enum = LLMProvider(request.provider)
            assistant = ClaudeCode(
                workspace_dir=request.workspace,
                max_iterations=request.max_iterations,
                llm_provider=provider_enum,
                llm_api_key=request.api_key,
                llm_model=request.model
            )

        # Execute
        success = assistant.run(request.request)

        # Get results
        plan_summary = assistant.planner.get_plan_summary()

        return {
            "success": success,
            "plan_summary": plan_summary,
            "steps": [
                {
                    "id": step.id,
                    "description": step.description,
                    "completed": step.completed,
                    "success": step.result.success if step.result else None,
                    "output": step.result.output if step.result else None
                }
                for step in assistant.planner.current_plan
            ]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=3001)