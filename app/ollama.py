"""Client for a local Ollama server (no paid API keys, all traffic stays local)."""

import httpx

from . import config


class OllamaUnavailable(Exception):
    """Raised when the local Ollama server cannot answer a request."""


async def ask_ollama(question: str, model: str | None = None) -> tuple[str, str]:
    """Return (answer, model_used) from Ollama's /api/generate endpoint."""
    chosen = model or config.OLLAMA_MODEL
    url = f"{config.OLLAMA_BASE_URL}/api/generate"
    payload = {"model": chosen, "prompt": question, "stream": False}
    try:
        async with httpx.AsyncClient(timeout=config.OLLAMA_TIMEOUT) as client:
            response = await client.post(url, json=payload)
    except httpx.HTTPError as exc:
        raise OllamaUnavailable(
            f"Cannot reach local Ollama at {config.OLLAMA_BASE_URL}: {exc}"
        ) from exc

    if response.status_code == 404:
        raise OllamaUnavailable(
            f"Ollama model '{chosen}' not found. Pull it with: ollama pull {chosen}"
        )
    if response.status_code >= 400:
        raise OllamaUnavailable(
            f"Ollama returned HTTP {response.status_code}: {response.text[:300]}"
        )

    data = response.json()
    answer = data.get("response", "")
    if not answer:
        raise OllamaUnavailable("Ollama returned an empty response")
    return answer.strip(), chosen


async def ollama_reachable() -> bool:
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            response = await client.get(f"{config.OLLAMA_BASE_URL}/api/tags")
        return response.status_code == 200
    except httpx.HTTPError:
        return False
