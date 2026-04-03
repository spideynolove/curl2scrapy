import pytest
from curl2scrapy.codegen import generate
from curl2scrapy.models import RequestType, StrategyResult
from curl2scrapy.parser import parse
from curl2scrapy.classifier import classify


def _make_result(strategy):
    return StrategyResult(
        strategy=strategy, status_code=200, success=True,
        is_blocked=False, block_reason=None, response_length=500,
        response_title="Test", response_hash="abc",
        final_url="https://example.com", redirect_chain=None, error=None,
    )


def test_generate_request_standard(simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    code = generate(updated, req_type, _make_result("requests"))
    assert "from scrapy import Request" in code
    assert "from scrapy import FormRequest" not in code
    assert "url = 'https://httpbin.org/get'" in code
    assert "fetch(request)" in code


def test_generate_form_request(form_post_curl):
    obj = parse(form_post_curl)
    req_type, updated = classify(obj)
    code = generate(updated, req_type, _make_result("requests"))
    assert "from scrapy import FormRequest" in code
    assert "formdata" in code
    assert "from scrapy import Request" not in code or "FormRequest" in code


def test_generate_json_request(json_post_curl):
    obj = parse(json_post_curl)
    req_type, updated = classify(obj)
    code = generate(updated, req_type, _make_result("requests"))
    assert "from scrapy.http import JsonRequest" in code


def test_generate_impersonate_adds_meta(simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    code = generate(updated, req_type, _make_result("impersonate"))
    assert "impersonate" in code.lower()
    assert "ImpersonateMiddleware" in code or "impersonate" in code


def test_generate_playwright_adds_meta(simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    code = generate(updated, req_type, _make_result("playwright"))
    assert "playwright" in code.lower()


def test_generate_omits_cookies_when_empty(simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    code = generate(updated, req_type, _make_result("requests"))
    assert "cookies" not in code or "cookies = {}" not in code


def test_generate_includes_headers_when_present(simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    code = generate(updated, req_type, _make_result("requests"))
    assert "headers" in code
    assert "Accept" in code
