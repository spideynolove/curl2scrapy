from __future__ import annotations

import hashlib
import re

import httpx

from curl2scrapy.diagnostics import detect_block, is_success
from curl2scrapy.models import CurlObject, ExecutionContext, StrategyResult
from curl2scrapy.strategies.base import Strategy


class RequestsLibStrategy(Strategy):
    name = "requests"

    def can_run(self) -> bool:
        return True  # httpx is a required dependency

    def attempt(self, curl_obj: CurlObject, ctx: ExecutionContext) -> StrategyResult:
        try:
            with httpx.Client(
                follow_redirects=ctx.follow_redirects,
                verify=ctx.verify_ssl,
                proxy=ctx.proxy,
                timeout=ctx.timeout,
            ) as client:
                response = client.request(
                    method=curl_obj.method,
                    url=curl_obj.url,
                    headers=curl_obj.headers,
                    cookies=curl_obj.cookies,
                    content=curl_obj.body.encode() if curl_obj.body else None,
                )
        except Exception as exc:
            return StrategyResult(
                strategy=self.name, status_code=None, success=False,
                is_blocked=False, block_reason=None, response_length=None,
                response_title=None, response_hash=None,
                final_url=None, redirect_chain=None, error=str(exc),
            )

        blocked, block_reason = detect_block(response)
        body_hash = hashlib.sha256(response.content).hexdigest()
        title = _extract_title(response.text)
        redirect_chain = [str(r.url) for r in response.history] if response.history else None

        return StrategyResult(
            strategy=self.name,
            status_code=response.status_code,
            success=is_success(response),
            is_blocked=blocked,
            block_reason=block_reason,
            response_length=len(response.content),
            response_title=title,
            response_hash=body_hash,
            final_url=str(response.url),
            redirect_chain=redirect_chain,
            error=None,
        )


def _extract_title(text: str) -> str | None:
    m = re.search(r"<title[^>]*>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
    return m.group(1).strip() if m else None
