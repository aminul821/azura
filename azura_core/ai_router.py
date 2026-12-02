"""Optional, provider-agnostic AI routing for Azura."""
import asyncio
import random
import time
from dataclasses import dataclass

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncOpenAI,
    AuthenticationError,
    RateLimitError,
)

import config


@dataclass
class ProviderRoute:
    name: str
    group: str
    model: str
    client: AsyncOpenAI
    cooldown_until: float = 0.0
    disabled: bool = False
    last_error: str | None = None


class AzuraProviderRouter:
    def __init__(self):
        self._lock = asyncio.Lock()
        self._group_cooldowns: dict[str, float] = {}
        self.routes: list[ProviderRoute] = []
        self._add_openai_routes()

    def _add(self, name, group, model, api_key, base_url):
        if api_key and model and base_url:
            self.routes.append(
                ProviderRoute(
                    name=name,
                    group=group,
                    model=model,
                    client=AsyncOpenAI(api_key=api_key, base_url=base_url, max_retries=0),
                )
            )

    def _add_openai_routes(self):
        groq_url = "https://api.groq.com/openai/v1"
        self._add("Groq", "groq", config.GROQ_PRIMARY_MODEL, config.GROQ_API_KEY, groq_url)
        if config.GROQ_FAST_MODEL != config.GROQ_PRIMARY_MODEL:
            self._add("Groq fast", "groq", config.GROQ_FAST_MODEL, config.GROQ_API_KEY, groq_url)
        self._add("Gemini", "gemini", config.GEMINI_MODEL, config.GEMINI_API_KEY, config.GEMINI_BASE_URL)
        self._add(
            "OpenRouter", "openrouter", config.OPENROUTER_MODEL,
            config.OPENROUTER_API_KEY, config.OPENROUTER_BASE_URL,
        )
        self._add(
            config.FALLBACK_PROVIDER_NAME, "fallback", config.FALLBACK_MODEL,
            config.FALLBACK_API_KEY, config.FALLBACK_BASE_URL,
        )

    @staticmethod
    def _retry_after(error: Exception) -> float:
        response = getattr(error, "response", None)
        raw = response.headers.get("retry-after") if response is not None else None
        try:
            return max(float(raw), 1.0) if raw else 30.0
        except ValueError:
            return 30.0

    async def _available(self, route):
        async with self._lock:
            return (
                not route.disabled
                and time.monotonic() >= route.cooldown_until
                and time.monotonic() >= self._group_cooldowns.get(route.group, 0)
            )

    async def _cooldown_group(self, route, seconds, reason):
        async with self._lock:
            self._group_cooldowns[route.group] = time.monotonic() + seconds
            route.last_error = reason

    async def _disable(self, route, reason):
        async with self._lock:
            route.disabled = True
            route.last_error = reason

    async def chat(self, messages, *, temperature=0.45, max_tokens=180):
        last_error = None
        for route in self.routes:
            if not await self._available(route):
                continue
            for attempt in range(2):
                try:
                    response = await asyncio.wait_for(
                        route.client.chat.completions.create(
                            model=route.model, messages=messages,
                            temperature=temperature, max_tokens=max_tokens,
                        ),
                        timeout=config.AI_REQUEST_TIMEOUT,
                    )
                    reply = response.choices[0].message.content
                    if reply and reply.strip():
                        route.last_error = None
                        return reply.strip(), f"{route.name} ({route.model})"
                    raise RuntimeError("Provider returned an empty response")
                except RateLimitError as error:
                    last_error = error
                    wait = self._retry_after(error)
                    if attempt == 0 and wait <= config.AI_SHORT_RETRY_SECONDS:
                        await asyncio.sleep(wait)
                        continue
                    await self._cooldown_group(route, wait, f"rate-limited for {int(wait)}s")
                    break
                except AuthenticationError as error:
                    last_error = error
                    await self._disable(route, "authentication failed")
                    break
                except APIStatusError as error:
                    last_error = error
                    if error.status_code in (502, 503, 504) and attempt == 0:
                        await asyncio.sleep(1.0 + random.uniform(0, 1.0))
                        continue
                    break
                except (
                    APIConnectionError,
                    APITimeoutError,
                    asyncio.TimeoutError,
                    OSError,
                ) as error:
                    # A provider may wrap a socket/TLS timeout in its own error
                    # class. Briefly skip this provider group so another model or
                    # provider gets a chance, rather than letting the plugin crash.
                    last_error = error
                    await self._cooldown_group(
                        route,
                        config.AI_SHORT_RETRY_SECONDS,
                        "connection timed out",
                    )
                    break
        raise RuntimeError("No configured AI provider is currently available") from last_error

    async def status(self):
        now = time.monotonic()
        async with self._lock:
            return [
                {
                    "route": route.name, "model": route.model,
                    "state": (
                        f"DISABLED ({route.last_error})" if route.disabled
                        else f"COOLDOWN ({int(max(route.cooldown_until, self._group_cooldowns.get(route.group, 0)) - now)}s)"
                        if max(route.cooldown_until, self._group_cooldowns.get(route.group, 0)) > now
                        else "READY"
                    ),
                }
                for route in self.routes
            ]

    async def close(self):
        clients = {id(route.client): route.client for route in self.routes}
        await asyncio.gather(*(client.close() for client in clients.values()), return_exceptions=True)


ai_router = AzuraProviderRouter()
