from dataclasses import fields
from curl2scrapy.models import CurlObject, ExecutionContext, StrategyResult, RequestType


def test_curl_object_fields():
    field_names = {f.name for f in fields(CurlObject)}
    assert "url" in field_names
    assert "method" in field_names
    assert "headers" in field_names
    assert "cookies" in field_names
    assert "body" in field_names
    assert "raw_curl" in field_names
    assert "content_type" in field_names
    assert "data_type" in field_names
    assert "form_fields" in field_names
    assert "query_params" in field_names
    assert "is_https" in field_names
    assert "has_auth" in field_names


def test_execution_context_defaults():
    ctx = ExecutionContext()
    assert ctx.timeout == 10
    assert ctx.follow_redirects is True
    assert ctx.verify_ssl is True
    assert ctx.proxy is None
    assert ctx.retries == 1


def test_strategy_result_fields():
    field_names = {f.name for f in fields(StrategyResult)}
    assert "strategy" in field_names
    assert "success" in field_names
    assert "is_blocked" in field_names
    assert "response_hash" in field_names
    assert "final_url" in field_names
    assert "redirect_chain" in field_names


def test_request_type_values():
    assert RequestType.REQUEST.value == "Request"
    assert RequestType.FORM_REQUEST.value == "FormRequest"
    assert RequestType.JSON_REQUEST.value == "JsonRequest"
    assert RequestType.MULTIPART.value == "MULTIPART"
