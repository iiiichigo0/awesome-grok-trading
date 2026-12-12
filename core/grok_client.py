"""Unified xAI Grok API Client with Native `x_search`, `web_search`, and `code_execution`.

Supports three execution backends seamlessly:
1. Official `xai-sdk` (if installed)
2. Pure-Python stdlib HTTPS client against `https://api.x.ai/v1/responses` (ZERO pip installs!)
3. Deterministic `--demo` mode with realistic xAI trading fixtures so anyone can test locally
   before adding an `XAI_API_KEY`.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any


XAI_RESPONSES_URL = "https://api.x.ai/v1/responses"

# Published late-2026 xAI API standard rates ($ per 1M tokens)
MODEL_PRICING_PER_1M: dict[str, tuple[float, float]] = {
    "grok-4.7": (2.00, 6.00),
    "grok-4.6": (2.00, 6.00),
    "grok-4.3": (1.25, 2.50),
    "grok-4.20-multi-agent": (1.25, 2.50),
    "grok-4.20-multi-agent-beta": (1.25, 2.50),
    "grok-build-0.1": (1.00, 2.00),
}


@dataclass
class GrokResponse:
    """Normalized response from xAI Responses API or demo engine."""

    text: str
    model: str
    citations: list[str] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    x_posts_fetched: int = 0
    estimated_cost_usd: float = 0.0
    raw: dict[str, Any] = field(default_factory=dict)

    def parse_json(self) -> dict[str, Any]:
        """Extract and parse the first JSON object from Grok's text response."""
        cleaned = self.text.strip()
        # Strip ```json ... ``` fences if present
        fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, re.DOTALL)
        if fence:
            cleaned = fence.group(1)
        else:
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end != -1 and end > start:
                cleaned = cleaned[start : end + 1]
        return json.loads(cleaned)


class GrokClient:
    """Thin, resilient client for Grok 4.7 / Grok 4.20 Multi-Agent / Grok 4.3."""

    def __init__(
        self,
        api_key: str | None = None,
        default_model: str | None = None,
        demo_mode: bool = False,
        timeout_seconds: int = 90,
    ) -> None:
        self.api_key = api_key or os.getenv("XAI_API_KEY", "").strip()
        self.default_model = default_model or os.getenv("GROK_MODEL", "grok-4.7")
        self.demo_mode = demo_mode or (not self.api_key)
        self.timeout_seconds = timeout_seconds

    @staticmethod
    def build_x_search_tool(
        allowed_handles: list[str] | None = None,
        excluded_handles: list[str] | None = None,
        hours_back: int | None = 24,
        enable_image_understanding: bool = False,
    ) -> dict[str, Any]:
        """Construct an xAI server-side `x_search` tool specification."""
        tool: dict[str, Any] = {"type": "x_search"}
        if allowed_handles:
            # xAI enforces a concise handle list per tool call; normalize without leading @
            tool["allowed_x_handles"] = [h.lstrip("@") for h in allowed_handles[:10]]
        if excluded_handles:
            tool["excluded_x_handles"] = [h.lstrip("@") for h in excluded_handles[:10]]
        if hours_back is not None and hours_back > 0:
            now = datetime.now(timezone.utc)
            tool["from_date"] = (now - timedelta(hours=hours_back)).strftime("%Y-%m-%d")
            tool["to_date"] = now.strftime("%Y-%m-%d")
        if enable_image_understanding:
            tool["enable_image_understanding"] = True
        return tool

    @staticmethod
    def build_web_search_tool(
        allowed_domains: list[str] | None = None,
        excluded_domains: list[str] | None = None,
    ) -> dict[str, Any]:
        tool: dict[str, Any] = {"type": "web_search"}
        if allowed_domains:
            tool["allowed_domains"] = allowed_domains[:5]
        if excluded_domains:
            tool["excluded_domains"] = excluded_domains[:5]
        return tool

    @staticmethod
    def estimate_cost(
        model: str,
        input_tokens: int,
        output_tokens: int,
        x_posts_fetched: int = 0,
        web_calls: int = 0,
    ) -> float:
        in_rate, out_rate = MODEL_PRICING_PER_1M.get(model, (2.00, 6.00))
        token_cost = (input_tokens / 1_000_000) * in_rate + (
            output_tokens / 1_000_000
        ) * out_rate
        # Server-side tool billing: ~$5 / 1,000 fetched X posts or web search calls
        tool_cost = (x_posts_fetched * 0.005) + (web_calls * 0.005)
        return round(token_cost + tool_cost, 6)

    def respond(
        self,
        prompt: str,
        *,
        system: str | None = None,
        model: str | None = None,
        tools: list[dict[str, Any]] | None = None,
        reasoning_effort: str | None = None,
        demo_payload: dict[str, Any] | None = None,
        demo_citations: list[str] | None = None,
    ) -> GrokResponse:
        """Send a request to xAI `/v1/responses` (or return deterministic demo fixture)."""
        chosen_model = model or self.default_model

        if self.demo_mode:
            payload_text = json.dumps(demo_payload or {"status": "demo"}, indent=2)
            return GrokResponse(
                text=payload_text,
                model=f"{chosen_model} (demo)",
                citations=demo_citations or [],
                tool_calls=tools or [],
                input_tokens=1450,
                output_tokens=620,
                x_posts_fetched=12 if any(t.get("type") == "x_search" for t in (tools or [])) else 0,
                estimated_cost_usd=self.estimate_cost(chosen_model, 1450, 620, 12 if tools else 0),
                raw={"demo": True},
            )

        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        body: dict[str, Any] = {
            "model": chosen_model,
            "input": messages,
        }
        if tools:
            body["tools"] = tools
        if reasoning_effort:
            body["reasoning"] = {"effort": reasoning_effort}

        req = urllib.request.Request(
            XAI_RESPONSES_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "User-Agent": "grok-trading/1.0",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"xAI API HTTP {exc.code}: {err_body[:500]}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"xAI API network error: {exc.reason}") from exc

        text, citations, tool_calls = self._extract_response_fields(data)
        usage = data.get("usage", {})
        in_tok = int(usage.get("input_tokens", 0))
        out_tok = int(usage.get("output_tokens", 0))
        cost = self.estimate_cost(chosen_model, in_tok, out_tok)

        return GrokResponse(
            text=text,
            model=data.get("model", chosen_model),
            citations=citations,
            tool_calls=tool_calls,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated_cost_usd=cost,
            raw=data,
        )

    @staticmethod
    def _extract_response_fields(
        data: dict[str, Any],
    ) -> tuple[str, list[str], list[dict[str, Any]]]:
        """Parse output text, citations, and server-side tool invocations from `/v1/responses`."""
        text_parts: list[str] = []
        citations: list[str] = []
        tool_calls: list[dict[str, Any]] = []

        if isinstance(data.get("output_text"), str):
            text_parts.append(data["output_text"])

        for item in data.get("output", []):
            item_type = item.get("type", "")
            if item_type == "message":
                for block in item.get("content", []):
                    if block.get("type") in ("output_text", "text") and block.get("text"):
                        text_parts.append(block["text"])
                    for ann in block.get("annotations", []):
                        url = ann.get("url")
                        if url and url not in citations:
                            citations.append(url)
            elif "search" in item_type or "code" in item_type:
                tool_calls.append(item)

        for url in data.get("citations", []):
            if isinstance(url, str) and url not in citations:
                citations.append(url)

        return "\n".join(text_parts).strip(), citations, tool_calls
