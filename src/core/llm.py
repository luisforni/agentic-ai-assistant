import json
from typing import AsyncIterator

import httpx

from .config import get_settings


class OllamaClient:
    def __init__(self) -> None:
        cfg = get_settings()
        self.base_url = cfg.ollama_base_url
        self.default_model = cfg.llm_model

    async def complete(self, messages: list[dict], model: str | None = None) -> str:
        model = model or self.default_model
        async with httpx.AsyncClient(timeout=120) as client:
            r = await client.post(
                f"{self.base_url}/api/chat",
                json={"model": model, "messages": messages, "stream": False},
            )
            r.raise_for_status()
            return r.json()["message"]["content"]

    async def stream(self, messages: list[dict], model: str | None = None) -> AsyncIterator[str]:
        model = model or self.default_model
        async with httpx.AsyncClient(timeout=120) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json={"model": model, "messages": messages, "stream": True},
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line:
                        continue
                    data = json.loads(line)
                    content = data.get("message", {}).get("content", "")
                    if content:
                        yield content
                    if data.get("done"):
                        return


llm = OllamaClient()
