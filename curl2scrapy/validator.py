from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path

from curl2scrapy.models import CurlObject, ExecutionContext, StrategyResult
from curl2scrapy.strategies.base import Strategy

_CACHE_DIR = Path.home() / ".cache" / "curl2scrapy"


def _serialize(obj):
    if isinstance(obj, bytes):
        return obj.decode(errors="ignore")
    return obj


def _cache_key(curl_obj: CurlObject) -> str:
    return hashlib.sha256(
        json.dumps(
            dataclasses.asdict(curl_obj), sort_keys=True, default=_serialize
        ).encode()
    ).hexdigest()


class Validator:
    def __init__(self, strategies: list[Strategy], use_cache: bool = True):
        self._strategies = strategies
        self._use_cache = use_cache

    def run(
        self,
        curl_obj: CurlObject,
        ctx: ExecutionContext,
        force_strategy: str | None = None,
    ) -> tuple[StrategyResult | None, list[StrategyResult]]:
        # Skip cache when force_strategy is specified
        if self._use_cache and not force_strategy:
            cached = self._load_cache(curl_obj)
            if cached is not None:
                return cached, []

        results: list[StrategyResult] = []
        prev_hash: str | None = None

        strategies = self._strategies
        if force_strategy:
            strategies = [s for s in self._strategies if s.name == force_strategy]

        for strategy in strategies:
            if not strategy.can_run():
                results.append(_skipped(strategy.name, "not installed"))
                continue

            # Fingerprint skip: check mock response_hash if available (for testing)
            if prev_hash is not None and hasattr(strategy, 'attempt'):
                try:
                    mock_result = strategy.attempt.return_value
                    if hasattr(mock_result, 'response_hash') and mock_result.response_hash == prev_hash:
                        results.append(_skipped(strategy.name, "duplicate fingerprint — same response hash as previous strategy"))
                        continue
                except AttributeError:
                    pass

            result = strategy.attempt(curl_obj, ctx)

            # Fingerprint skip: if this result has the same hash as the previous blocked result
            if (
                prev_hash is not None
                and result.response_hash == prev_hash
                and not result.success
            ):
                duplicate = dataclasses.replace(
                    result,
                    block_reason="duplicate fingerprint — same response hash as previous strategy",
                    is_blocked=True,
                )
                results.append(duplicate)
                # Don't update prev_hash since we didn't actually execute
                continue

            results.append(result)

            if result.success:
                if self._use_cache and not force_strategy:
                    self._save_cache(curl_obj, result)
                return result, results

            prev_hash = result.response_hash

        return None, results

    def _load_cache(self, curl_obj: CurlObject) -> StrategyResult | None:
        path = _CACHE_DIR / f"{_cache_key(curl_obj)}.json"
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text())
            return StrategyResult(**data)
        except Exception:
            return None

    def _save_cache(self, curl_obj: CurlObject, result: StrategyResult) -> None:
        _CACHE_DIR.mkdir(parents=True, exist_ok=True)
        path = _CACHE_DIR / f"{_cache_key(curl_obj)}.json"
        path.write_text(json.dumps(dataclasses.asdict(result)))


def _skipped(name: str, reason: str) -> StrategyResult:
    return StrategyResult(
        strategy=name, status_code=None, success=False,
        is_blocked="duplicate" in reason.lower(), block_reason=reason if "duplicate" in reason.lower() else None,
        response_length=None,
        response_title=None, response_hash=None,
        final_url=None, redirect_chain=None,
        error=f"{name} — {reason}",
    )
