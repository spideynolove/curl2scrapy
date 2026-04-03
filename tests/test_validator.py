import pytest
from unittest.mock import MagicMock
from curl2scrapy.validator import Validator
from curl2scrapy.models import ExecutionContext, StrategyResult


def _make_result(strategy, success, is_blocked=False, response_hash=None, error=None):
    return StrategyResult(
        strategy=strategy, status_code=200 if success else 403,
        success=success, is_blocked=is_blocked,
        block_reason="blocked" if is_blocked else None,
        response_length=500, response_title=None,
        response_hash=response_hash or f"hash_{strategy}",
        final_url="https://example.com",
        redirect_chain=None, error=error,
    )


def _mock_strategy(name, success, is_blocked=False, response_hash=None, can_run=True):
    s = MagicMock()
    s.name = name
    s.can_run.return_value = can_run
    s.attempt.return_value = _make_result(name, success, is_blocked, response_hash)
    return s


def test_returns_first_success(simple_curl_obj, default_ctx):
    s1 = _mock_strategy("requests", success=False)
    s2 = _mock_strategy("scrapy_std", success=True)
    s3 = _mock_strategy("impersonate", success=True)

    v = Validator([s1, s2, s3], use_cache=False)
    winner, results = v.run(simple_curl_obj, default_ctx)

    assert winner is not None
    assert winner.strategy == "scrapy_std"
    assert len(results) == 2  # stopped after s2 succeeded
    s3.attempt.assert_not_called()


def test_returns_none_when_all_fail(simple_curl_obj, default_ctx):
    strategies = [
        _mock_strategy("requests", success=False),
        _mock_strategy("scrapy_std", success=False),
    ]
    v = Validator(strategies, use_cache=False)
    winner, results = v.run(simple_curl_obj, default_ctx)

    assert winner is None
    assert len(results) == 2


def test_skips_strategy_when_cant_run(simple_curl_obj, default_ctx):
    s1 = _mock_strategy("requests", success=False)
    s2 = _mock_strategy("impersonate", success=True, can_run=False)
    s3 = _mock_strategy("playwright", success=True)

    v = Validator([s1, s2, s3], use_cache=False)
    winner, results = v.run(simple_curl_obj, default_ctx)

    s2.attempt.assert_not_called()
    assert winner.strategy == "playwright"


def test_fingerprint_skip_on_identical_hash(simple_curl_obj, default_ctx):
    """When two consecutive strategies return the same response hash, skip the second."""
    same_hash = "deadbeef" * 8
    s1 = _mock_strategy("requests", success=False, is_blocked=True, response_hash=same_hash)
    s2 = _mock_strategy("scrapy_std", success=False, is_blocked=True, response_hash=same_hash)
    s3 = _mock_strategy("impersonate", success=True)

    v = Validator([s1, s2, s3], use_cache=False)
    winner, results = v.run(simple_curl_obj, default_ctx)

    # s2 was skipped due to matching hash → recorded with block_reason "duplicate fingerprint"
    s2.attempt.assert_not_called()
    skipped = next(r for r in results if r.strategy == "scrapy_std")
    assert "duplicate" in (skipped.block_reason or "").lower()


def test_forced_strategy(simple_curl_obj, default_ctx):
    """--strategy flag forces exactly one strategy."""
    s1 = _mock_strategy("requests", success=False)
    s2 = _mock_strategy("scrapy_std", success=True)

    v = Validator([s1, s2])
    winner, results = v.run(simple_curl_obj, default_ctx, force_strategy="scrapy_std")

    s1.attempt.assert_not_called()
    assert winner.strategy == "scrapy_std"
    assert len(results) == 1
