from __future__ import annotations

import dataclasses
import json

import yaml

from curl2scrapy.models import StrategyResult

MIN_CONTENT_LENGTH = 200

BLOCK_SIGNALS: list[tuple[str, str]] = [
    ("cf-ray", "header"),
    ("x-amz-cf-id", "header"),
    ("captcha", "body"),
    ("attention required", "body"),
    ("access denied", "body"),
    ("bot detection", "body"),
    ("unusual traffic", "body"),
    ("verify you are human", "body"),
    ("enable javascript", "body"),
    ("cf-browser-verification", "body"),
    ("cloudflare", "body"),
    ("checking your browser", "body"),
    ("ddos protection", "body"),
    ("incapsula", "body"),
    ("akamai", "body"),
]


def detect_block(response) -> tuple[bool, str | None]:
    """Return (is_blocked, reason_string | None)."""
    headers_lower = {k.lower(): v for k, v in response.headers.items()}
    body_lower = response.text.lower() if hasattr(response, "text") else ""

    for signal, location in BLOCK_SIGNALS:
        if location == "header" and signal in headers_lower:
            return True, f"{signal} header detected"
        if location == "body" and signal in body_lower:
            return True, f'"{signal}" found in response body'

    return False, None


def has_meaningful_html(response) -> bool:
    text = response.text if hasattr(response, "text") else ""
    return "<title>" in text or "<body" in text


def is_success(response) -> bool:
    if response.status_code >= 400:
        return False
    blocked, _ = detect_block(response)
    if blocked:
        return False
    if len(response.content) < MIN_CONTENT_LENGTH:
        return False
    ct = ""
    if hasattr(response, "headers"):
        ct = response.headers.get("Content-Type", "")
    if "text/html" in ct:
        if not has_meaningful_html(response):
            return False
    return True


class DiagnosticReport:
    def __init__(self, results: list[StrategyResult]):
        self.results = results

    def _build(self) -> dict:
        attempts = []
        for r in self.results:
            attempts.append({
                k: v for k, v in dataclasses.asdict(r).items()
                if v is not None
            })
        causes, recommendations = _diagnose(self.results)
        return {
            "attempts": attempts,
            "final_diagnosis": causes,
            "recommendations": recommendations,
        }

    def to_yaml(self) -> str:
        return yaml.dump(self._build(), default_flow_style=False, allow_unicode=True)

    def to_json(self) -> str:
        return json.dumps(self._build(), indent=2)


def _diagnose(results: list[StrategyResult]) -> tuple[list[str], list[str]]:
    causes: list[str] = []
    recommendations: list[str] = []

    reasons = " ".join(r.block_reason or "" for r in results).lower()

    if "cf-ray" in reasons or "cloudflare" in reasons:
        causes.append("Site uses Cloudflare bot protection")
        recommendations.append("Refresh cookies from a live browser session and retry")

    if "captcha" in reasons:
        causes.append("CAPTCHA challenge detected — session may be expired")
        recommendations.append("Refresh cookies from a live browser session and retry")

    if not any(r.strategy == "impersonate" and r.error is None for r in results):
        recommendations.append("Install scrapy-impersonate: pip install scrapy-impersonate")

    if not any(r.strategy == "playwright" and r.error is None for r in results):
        recommendations.append("Install scrapy-playwright: pip install scrapy-playwright && playwright install")

    if not causes:
        causes.append("All strategies failed — site may require authentication or session state")

    return causes, recommendations
