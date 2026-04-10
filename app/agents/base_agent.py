from __future__ import annotations

"""
BaseAgent — the core agent loop inspired by Agent Zero.

Provider priority (first configured key wins, then falls back down the chain):
  1. LLM_PROVIDER env var (explicit choice)
  2. Anthropic (Claude)
  3. OpenRouter  — free models: Gemini Flash, DeepSeek, Qwen, Llama
  4. Gemini      — direct Google API (free tier)
  5. DeepSeek    — direct API (near-free)
  6. Qwen        — Alibaba DashScope (free tier)
  7. HuggingFace — last resort

OpenRouter is the recommended default: one key, 300+ models, free options available.
"""

import logging
from pathlib import Path
from typing import Any

from pydantic_ai import Agent
from pydantic_ai.models.fallback import FallbackModel

from app.agents.memory_store import recall_memories
from app.agents.tools import (
    tool_read_context,
    tool_recall_memory,
    tool_save_idea,
    tool_save_memory,
    tool_write_context,
)
from app.config import settings

logger = logging.getLogger(__name__)


def _load_soul() -> str:
    soul_path = Path(__file__).with_name("soul.md")
    return soul_path.read_text(encoding="utf-8") if soul_path.exists() else ""


def _resolve_model() -> Any:
    """
    Build the model (or FallbackModel chain) based on available API keys.

    Pydantic AI native provider strings:
      - "anthropic:<model>"
      - "openrouter:<model>"   — OpenRouter (OpenAI-compat, 300+ models)
      - "google-gla:<model>"   — Gemini via Generative Language API
      - "openai:<model>"       — used for DeepSeek / Qwen via custom base_url

    FallbackModel tries each in order; moves to next on any API error.
    """
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider

    candidates = []

    # --- Explicit provider override ---
    provider = settings.llm_provider.lower()

    if provider == "anthropic" and settings.anthropic_api_key:
        return f"anthropic:{settings.anthropic_model}"

    if provider == "openrouter" and settings.openrouter_api_key:
        return f"openrouter:{settings.openrouter_model}"

    if provider == "gemini" and settings.gemini_api_key:
        return f"google-gla:{settings.gemini_model}"

    if provider == "deepseek" and settings.deepseek_api_key:
        deepseek_provider = OpenAIProvider(
            base_url="https://api.deepseek.com/v1",
            api_key=settings.deepseek_api_key,
        )
        return OpenAIChatModel(settings.deepseek_model, provider=deepseek_provider)

    if provider == "qwen" and settings.dashscope_api_key:
        qwen_provider = OpenAIProvider(
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            api_key=settings.dashscope_api_key,
        )
        return OpenAIChatModel(settings.qwen_model, provider=qwen_provider)

    # --- Auto-detect: build fallback chain from whatever keys are present ---
    if settings.openrouter_api_key:
        candidates.append(f"openrouter:{settings.openrouter_model}")

    if settings.anthropic_api_key:
        candidates.append(f"anthropic:{settings.anthropic_model}")

    if settings.gemini_api_key:
        candidates.append(f"google-gla:{settings.gemini_model}")

    if settings.deepseek_api_key:
        deepseek_provider = OpenAIProvider(
            base_url="https://api.deepseek.com/v1",
            api_key=settings.deepseek_api_key,
        )
        candidates.append(OpenAIChatModel(settings.deepseek_model, provider=deepseek_provider))

    if settings.dashscope_api_key:
        qwen_provider = OpenAIProvider(
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            api_key=settings.dashscope_api_key,
        )
        candidates.append(OpenAIChatModel(settings.qwen_model, provider=qwen_provider))

    if settings.huggingface_api_key:
        candidates.append(f"huggingface:{settings.llm_model}")

    if not candidates:
        raise RuntimeError("No LLM API key configured. Set at least one in .env")

    if len(candidates) == 1:
        return candidates[0]

    return FallbackModel(*candidates)


def _build_agent(agent_id: str = "agent0") -> Agent:
    soul = _load_soul()
    memories = recall_memories(agent_id=agent_id, limit=settings.agent_memory_limit)
    memory_block = ""
    if memories:
        lines = [f"- [{m['kind']}] {m['title']}: {m['content'][:200]}" for m in memories]
        memory_block = "\n\n## Recalled Memories\n" + "\n".join(lines)

    system_prompt = soul + memory_block + "\n\nBe concise. Use tools when needed."
    model = _resolve_model()

    ag = Agent(model, instructions=system_prompt)
    ag.tool(tool_save_idea)
    ag.tool(tool_save_memory)
    ag.tool(tool_recall_memory)
    ag.tool(tool_read_context)
    ag.tool(tool_write_context)
    return ag


def run_agent(
    message: str,
    agent_id: str = "agent0",
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Run the agent loop with reflection support.
    If the model response contains [REFLECT], the agent re-runs on its own output.
    """
    try:
        ag = _build_agent(agent_id)
    except RuntimeError as exc:
        return {"reply": str(exc), "iterations": 0, "error": "no_api_key"}

    ctx_block = ""
    if context:
        ctx_block = "\n\nContext:\n" + "\n".join(f"  {k}: {v}" for k, v in context.items())

    prompt = message + ctx_block
    iterations = 0

    for _ in range(settings.agent_max_iterations):
        iterations += 1
        try:
            result = ag.run_sync(prompt)
            reply = result.output or ""
            if "[REFLECT]" not in reply:
                return {"reply": reply, "iterations": iterations}
            prompt = f"Your previous response:\n{reply}\n\nReflect and improve your answer."
        except Exception as exc:
            logger.exception("Agent error on iteration %d", iterations)
            return {"reply": "Agent encountered an error.", "iterations": iterations, "error": str(exc)}

    return {"reply": "Max iterations reached.", "iterations": iterations}

