import json

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from ..agents.supervisor import agent_graph
from ..core.config import get_settings
from ..core.llm import llm

app = FastAPI(title="AskOps", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    model: str | None = None
    history: list[dict] | None = None


@app.get("/health")
async def health() -> dict:
    cfg = get_settings()
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            r = await client.get(f"{cfg.ollama_base_url}/api/tags")
            models = [m["name"] for m in r.json().get("models", [])]
        return {"status": "ok", "ollama": "connected", "models": models, "default_model": cfg.llm_model}
    except Exception:
        return {"status": "ok", "ollama": "unreachable", "models": [], "default_model": cfg.llm_model}


@app.get("/api/models")
async def list_models():
    cfg = get_settings()
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            r = await client.get(f"{cfg.ollama_base_url}/api/tags")
            models = [m["name"] for m in r.json().get("models", [])]
        return {"models": models, "default": cfg.llm_model}
    except Exception as e:
        return {"models": [], "error": str(e)}


@app.post("/api/chat")
async def chat(req: ChatRequest):
    initial_state: dict = {
        "message": req.message,
        "history": req.history or [],
        "route": "",
        "context": "",
        "system_prompt": "",
        "blocked": False,
        "block_reason": "",
    }

    state = await agent_graph.ainvoke(initial_state)

    # Blocked by guardrails
    if state.get("blocked"):
        reason = state.get("block_reason", "unknown")

        async def blocked_stream():
            msg = "⚠️ Tu mensaje fue bloqueado por las políticas de seguridad." if reason == "jailbreak_attempt" else f"⚠️ Request blocked: {reason}"
            yield f"data: {json.dumps({'content': msg, 'meta': {'route': 'blocked'}})}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(blocked_stream(), media_type="text/event-stream")

    # Build message list for the final LLM call
    messages: list[dict] = []
    if state.get("system_prompt"):
        messages.append({"role": "system", "content": state["system_prompt"]})
    for h in (req.history or []):
        messages.append(h)
    messages.append({"role": "user", "content": state["message"]})

    route = state.get("route", "general")
    model = req.model or get_settings().llm_model

    async def stream():
        # First event: routing metadata (used by the frontend to show agent badge)
        yield f"data: {json.dumps({'meta': {'route': route}})}\n\n"
        try:
            async for token in llm.stream(messages, model=model):
                yield f"data: {json.dumps({'content': token})}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")
