from __future__ import annotations

import logging

import sentry_sdk
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.webhooks.router import router as webhooks_router

if settings.sentry_dsn:
    sentry_sdk.init(dsn=settings.sentry_dsn, traces_sample_rate=0.2)

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="AI OS",
    version="0.2.0",
    description="Event-driven AI Operating System with multi-agent support",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhooks_router, prefix="/webhooks")


@app.get("/health")
def health() -> dict:
    """Basic liveness probe."""
    return {
        "ok": True,
        "version": app.version,
        "llm_provider": settings.llm_provider,
        "llm_model": (
            settings.openrouter_model if settings.llm_provider == "openrouter"
            else settings.anthropic_model if settings.llm_provider == "anthropic"
            else settings.gemini_model if settings.llm_provider == "gemini"
            else settings.deepseek_model if settings.llm_provider == "deepseek"
            else settings.qwen_model if settings.llm_provider == "qwen"
            else settings.llm_model
        ),
    }


@app.get("/health/detailed")
def health_detailed() -> dict:
    """Detailed health — checks DB and Redis connectivity."""
    from app.workflows.engine import run_workflow
    try:
        result = run_workflow("content.health_check", {})
        return {"ok": result.get("healthy", False), "services": result.get("services", {})}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


@app.get("/memories")
def list_memories(agent_id: str = "agent0", limit: int = 20) -> dict:
    """Inspect agent long-term memory."""
    from app.agents.memory_store import recall_memories
    return {"memories": recall_memories(agent_id=agent_id, limit=limit)}


@app.delete("/memories/{memory_id}")
def delete_memory(memory_id: str) -> dict:
    from app.agents.memory_store import forget_memory
    deleted = forget_memory(memory_id)
    return {"deleted": deleted}


@app.websocket("/ws/agent")
async def agent_ws(websocket: WebSocket) -> None:
    """
    WebSocket endpoint for real-time agent interaction.
    Send a JSON message: {"message": "your prompt"}
    Receive streaming agent response tokens.
    """
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_json()
            message = data.get("message", "")
            if not message:
                await websocket.send_json({"error": "empty message"})
                continue

            from app.agents.base_agent import run_agent
            result = run_agent(message)
            await websocket.send_json({
                "reply": result.get("reply", ""),
                "iterations": result.get("iterations", 0),
            })
    except WebSocketDisconnect:
        pass
