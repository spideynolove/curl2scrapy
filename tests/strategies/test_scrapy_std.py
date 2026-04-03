import json
import pytest
from unittest.mock import patch, MagicMock
from curl2scrapy.strategies.scrapy_std import ScrapyStdStrategy


@pytest.fixture
def strategy():
    return ScrapyStdStrategy()


def test_strategy_name(strategy):
    assert strategy.name == "scrapy_std"


def test_can_run(strategy):
    assert strategy.can_run() is True


def test_successful_attempt(strategy, simple_curl_obj, default_ctx):
    fake_output = json.dumps({
        "status_code": 200,
        "url": "https://httpbin.org/get",
        "body_text": '{"args": {}}' * 30,
        "body_length": 400,
        "headers": {"Content-Type": "application/json"},
        "redirect_chain": [],
    })
    with patch("curl2scrapy.strategies.scrapy_std.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout=fake_output, stderr="")
        result = strategy.attempt(simple_curl_obj, default_ctx)

    assert result.strategy == "scrapy_std"
    assert result.status_code == 200
    assert result.success is True


def test_subprocess_error(strategy, simple_curl_obj, default_ctx):
    with patch("curl2scrapy.strategies.scrapy_std.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=1, stdout="", stderr="Connection refused")
        result = strategy.attempt(simple_curl_obj, default_ctx)

    assert result.success is False
    assert result.error is not None


def test_blocked_response(strategy, simple_curl_obj, default_ctx):
    fake_output = json.dumps({
        "status_code": 200,
        "url": "https://httpbin.org/get",
        "body_text": "captcha required " * 30,
        "body_length": 500,
        "headers": {"cf-ray": "abc"},
        "redirect_chain": [],
    })
    with patch("curl2scrapy.strategies.scrapy_std.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout=fake_output, stderr="")
        result = strategy.attempt(simple_curl_obj, default_ctx)

    assert result.is_blocked is True
    assert result.success is False
