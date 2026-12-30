"""Optional Grok analysis over redacted evidence.

Uses only the Python standard library. The API key is read from the
environment and is never written to disk or included in reports.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

from .engine import IncidentReport

DEFAULT_BASE_URL = "https://api.grok.com/v1"
DEFAULT_MODEL = "grok-4.7"


class GrokNotConfigured(RuntimeError):
    pass


def _extract_text(payload: dict) -> str:
    if isinstance(payload.get("output_text"), str) and payload["output_text"].strip():
        return payload["output_text"].strip()
    parts: list[str] = []
    for item in payload.get("output", []) or []:
        for content in item.get("content", []) or []:
            text = content.get("text")
            if isinstance(text, str) and text.strip():
                parts.append(text.strip())
    return "\n".join(parts)


def analyze_with_grok(report: IncidentReport, timeout: int = 60) -> str:
    api_key = os.environ.get("XAI_API_KEY") or os.environ.get("GROK_API_KEY")
    if not api_key:
        raise GrokNotConfigured(
            "Set XAI_API_KEY (or GROK_API_KEY) to enable Grok analysis, "
            "or run without --ai grok for the offline deterministic report."
        )
    model = os.environ.get("GROK_MODEL", DEFAULT_MODEL)
    base_url = os.environ.get("GROK_BASE_URL", DEFAULT_BASE_URL).rstrip("/")

    prompt = {
        "category": report.category,
        "severity": report.severity,
        "matched_signals": report.matched_signals,
        "evidence_redacted": report.evidence,
        "runbook_checks": report.checks,
    }
    body = {
        "model": model,
        "input": [
            {
                "role": "system",
                "content": (
                    "You are an IT operations triage assistant. Use only the redacted "
                    "evidence provided. Separate facts from hypotheses, name the next "
                    "three checks in order, and flag any action that needs human approval. "
                    "Never claim you executed a fix. Keep the answer under 250 words."
                ),
            },
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=False, indent=2)},
        ],
    }
    request = urllib.request.Request(
        f"{base_url}/responses",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Grok API returned HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach Grok API: {exc.reason}") from exc

    text = _extract_text(payload)
    if not text:
        raise RuntimeError("Grok API returned no readable text output.")
    return text
