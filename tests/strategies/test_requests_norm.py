# tests/strategies/test_requests_norm.py
import pytest
import respx
import httpx
from curl2scrapy.strategies.requests_norm import RequestsNormStrategy, _merge_browser_headers


@pytest.fixture
def strategy():
    return RequestsNormStrategy()


def test_strategy_name(strategy):
    assert strategy.name == "requests_norm"


def test_injects_browser_headers(strategy):
    merged = _merge_browser_headers({"Accept": "application/json"})
    assert "User-Agent" in merged
    assert "Accept-Language" in merged
    assert "Accept-Encoding" in merged


def test_original_headers_take_priority():
    merged = _merge_browser_headers({"User-Agent": "MyBot/1.0"})
    assert merged["User-Agent"] == "MyBot/1.0"


@respx.mock
def test_attempt_success(strategy, simple_curl_obj, default_ctx):
    respx.get("https://httpbin.org/get").mock(
        return_value=httpx.Response(200, content=b'{"args": {}}' * 30)
    )
    result = strategy.attempt(simple_curl_obj, default_ctx)
    assert result.strategy == "requests_norm"
    assert result.success is True
