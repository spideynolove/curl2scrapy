from __future__ import annotations

import dataclasses

from curl2scrapy.models import CurlObject, ExecutionContext, StrategyResult
from curl2scrapy.strategies.requests_lib import RequestsLibStrategy

_BROWSER_DEFAULTS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}


def _merge_browser_headers(original: dict[str, str]) -> dict[str, str]:
    merged = {**_BROWSER_DEFAULTS}
    merged.update(original)
    return merged


class RequestsNormStrategy(RequestsLibStrategy):
    name = "requests_norm"

    def attempt(self, curl_obj: CurlObject, ctx: ExecutionContext) -> StrategyResult:
        normalized = dataclasses.replace(
            curl_obj,
            headers=_merge_browser_headers(curl_obj.headers),
        )
        result = super().attempt(normalized, ctx)
        return dataclasses.replace(result, strategy=self.name)
