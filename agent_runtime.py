from __future__ import annotations

"""Single-call Groq adapter with payload limits, pacing and usage telemetry."""
import json
import os
import time
import urllib.error
import urllib.request
from typing import Any

from groq_governor import before_request, record_response, record_rate_limit, write_metrics

class AgentUnavailable(RuntimeError):
    pass

def parse_json_object(content: Any) -> dict[str, Any]:
    """Normalize common JSON-mode response shapes from OpenAI-compatible model APIs."""
    if isinstance(content, dict):
        return content
    if isinstance(content, list):
        text_parts = [str(item.get("text", "")) for item in content
                      if isinstance(item, dict) and item.get("type") in ("text", "output_text")]
        if text_parts:
            content = "\n".join(text_parts)
        elif all(isinstance(item, dict) for item in content):
            return {"scenes": content}
        else:
            raise ValueError(f"Model response must contain a JSON object; received list of {len(content)} items")
    if not isinstance(content, str):
        raise ValueError(f"Model response must be text or an object; received {type(content).__name__}")
    text = content.strip()
    if not text:
        raise ValueError("Model returned an empty JSON response")
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            parsed = json.loads(text[start:end + 1])
        else:
            start, end = text.find("["), text.rfind("]")
            if start >= 0 and end > start:
                parsed = json.loads(text[start:end + 1])
            else:
                raise ValueError(f"Model response did not contain JSON: {text[:240]}")
    if isinstance(parsed, dict):
        return parsed
    if isinstance(parsed, list) and all(isinstance(item, dict) for item in parsed):
        return {"scenes": parsed}
    if isinstance(parsed, str):
        return parse_json_object(parsed)
    raise ValueError(f"Model response must be a JSON object; received {type(parsed).__name__}: {text[:240]}")


class FreeLLM:
    def __init__(self) -> None:
        self.api_key = os.getenv("GROQ_API_KEY", "").strip()
        self.model = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
        self.endpoint = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1/chat/completions")
        self.max_completion_tokens = max(256, int(os.getenv("GROQ_MAX_COMPLETION_TOKENS", "2500")))

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def json_completion(self, system: str, user: str, temperature: float = 0.35) -> dict[str, Any]:
        if not self.available:
            raise AgentUnavailable("No GROQ_API_KEY configured")
        payload = {
            "model": self.model,
            "temperature": temperature,
            "max_completion_tokens": self.max_completion_tokens,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        try:
            before_request(len(body), max(1, (len(body) + 2) // 3) + self.max_completion_tokens)
            # Retry only transient throttling/server errors, respecting server guidance.
            for attempt in range(3):
                request = urllib.request.Request(
                    self.endpoint, data=body,
                    headers={"Authorization": "Bearer " + self.api_key,
                             "Content-Type": "application/json",
                             "User-Agent": "stick-animate-groq-governor/1.0"},
                    method="POST",
                )
                try:
                    with urllib.request.urlopen(request, timeout=90) as response:
                        result = json.loads(response.read().decode("utf-8"))
                        record_response(result.get("usage"), response.headers, response.status)
                    write_metrics()
                    content = result["choices"][0]["message"].get("content")
                    return parse_json_object(content)
                except urllib.error.HTTPError as exc:
                    detail = exc.read(2000).decode("utf-8", errors="replace").strip()
                    if exc.code == 429:
                        record_rate_limit()
                    if exc.code in (429, 500, 502, 503, 504) and attempt < 2:
                        retry = exc.headers.get("retry-after")
                        delay = float(retry) if retry and retry.replace(".", "", 1).isdigit() else min(30, 5 * (attempt + 1))
                        time.sleep(max(1, delay))
                        continue
                    record_response(None, exc.headers, exc.code)
                    write_metrics()
                    raise AgentUnavailable(f"LLM request failed: HTTP {exc.code} {exc.reason}: {detail[:1200]}")
            raise AgentUnavailable("LLM request exhausted retry attempts")
        except (urllib.error.URLError, TimeoutError, KeyError, IndexError, json.JSONDecodeError, ValueError) as exc:
            write_metrics()
            if isinstance(exc, AgentUnavailable):
                raise
            raise AgentUnavailable(f"LLM request failed: {exc}") from exc
