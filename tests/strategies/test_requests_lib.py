from __future__ import annotations

import pytest
import respx
import httpx
from curl2scrapy.strategies.requests_lib import RequestsLibStrategy
from curl2scrapy.models import ExecutionContext


@pytest.fixture
def strategy():
    return RequestsLibStrategy()


def test_can_run(strategy):
    assert strategy.can_run() is True


def test_strategy_name(strategy):
    assert strategy.name == "requests"


@respx.mock
def test_successful_attempt(strategy, simple_curl_obj, default_ctx):
    respx.get("https://httpbin.org/get").mock(
        return_value=httpx.Response(200, content=b'{"args": {}}' * 30)
    )
    result = strategy.attempt(simple_curl_obj, default_ctx)
    assert result.strategy == "requests"
    assert result.status_code == 200
    assert result.success is True
    assert result.is_blocked is False
    assert result.response_hash is not None


@respx.mock
def test_blocked_attempt(strategy, simple_curl_obj, default_ctx):
    respx.get("https://httpbin.org/get").mock(
        return_value=httpx.Response(
            200,
            headers={"cf-ray": "abc123"},
            content=b"Checking your browser " * 20,
        )
    )
    result = strategy.attempt(simple_curl_obj, default_ctx)
    assert result.success is False
    assert result.is_blocked is True
    assert result.block_reason is not None


@respx.mock
def test_redirect_chain_captured(strategy, simple_curl_obj, default_ctx):
    respx.get("https://httpbin.org/get").mock(
        return_value=httpx.Response(
            200,
            content=b'{"data": "ok"}' * 20,
            headers={"Content-Type": "application/json"},
        )
    )
    result = strategy.attempt(simple_curl_obj, default_ctx)
    assert result.final_url is not None


@respx.mock
def test_error_handling(strategy, simple_curl_obj, default_ctx):
    respx.get("https://httpbin.org/get").mock(side_effect=httpx.ConnectError("refused"))
    result = strategy.attempt(simple_curl_obj, default_ctx)
    assert result.success is False
    assert result.error is not None
