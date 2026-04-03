# tests/test_diagnostics.py
import pytest
import json
from unittest.mock import MagicMock
from curl2scrapy.diagnostics import detect_block, is_success, has_meaningful_html, DiagnosticReport
from curl2scrapy.models import StrategyResult


def _mock_response(status=200, content_type="application/json", body="", headers=None):
    r = MagicMock()
    r.status_code = status
    r.content = body.encode()
    r.text = body
    r.headers = {"Content-Type": content_type, **(headers or {})}
    return r


def test_detect_block_cf_ray_header():
    r = _mock_response(headers={"cf-ray": "abc123"})
    blocked, reason = detect_block(r)
    assert blocked is True
    assert "cf-ray" in reason


def test_detect_block_captcha_body():
    r = _mock_response(body="Please complete the captcha to continue")
    blocked, reason = detect_block(r)
    assert blocked is True
    assert "captcha" in reason.lower()


def test_detect_block_cloudflare_body():
    r = _mock_response(body="Checking your browser before accessing cloudflare protected site")
    blocked, reason = detect_block(r)
    assert blocked is True


def test_detect_block_clean_response():
    r = _mock_response(body='{"data": [1, 2, 3]}')
    blocked, reason = detect_block(r)
    assert blocked is False
    assert reason is None


def test_is_success_clean_json():
    r = _mock_response(body='{"data": [1, 2, 3]}' * 20)  # > 200 bytes
    assert is_success(r) is True


def test_is_success_fails_on_4xx():
    r = _mock_response(status=403, body="Forbidden" * 30)
    assert is_success(r) is False


def test_is_success_fails_on_block():
    r = _mock_response(body="captcha required " * 20, headers={"cf-ray": "x"})
    assert is_success(r) is False


def test_is_success_fails_on_short_body():
    r = _mock_response(body="ok")  # < 200 bytes
    assert is_success(r) is False


def test_is_success_html_without_structure():
    r = _mock_response(content_type="text/html", body="<p>Loading...</p>" * 5)
    assert is_success(r) is False


def test_is_success_html_with_structure():
    r = _mock_response(
        content_type="text/html",
        body="<html><head><title>Results</title></head><body>" + "x" * 300 + "</body></html>",
    )
    assert is_success(r) is True


def test_diagnostic_report_to_yaml():
    results = [
        StrategyResult(
            strategy="requests", status_code=403, success=False,
            is_blocked=True, block_reason="cf-ray header",
            response_length=500, response_title=None,
            response_hash="abc123", final_url="https://example.com",
            redirect_chain=None, error=None,
        )
    ]
    report = DiagnosticReport(results)
    yaml_out = report.to_yaml()
    assert "strategy: requests" in yaml_out
    assert "cf-ray header" in yaml_out


def test_diagnostic_report_to_json():
    results = [
        StrategyResult(
            strategy="requests", status_code=403, success=False,
            is_blocked=True, block_reason="cf-ray header",
            response_length=500, response_title=None,
            response_hash="abc123", final_url="https://example.com",
            redirect_chain=None, error=None,
        )
    ]
    report = DiagnosticReport(results)
    data = json.loads(report.to_json())
    assert data["attempts"][0]["strategy"] == "requests"
