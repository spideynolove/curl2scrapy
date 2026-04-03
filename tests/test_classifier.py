# tests/test_classifier.py
import pytest
from curl2scrapy.classifier import classify
from curl2scrapy.models import RequestType
from curl2scrapy.parser import parse


def test_classify_get_no_body(simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    assert req_type == RequestType.REQUEST
    assert updated.data_type is None


def test_classify_json_by_content_type(json_post_curl):
    obj = parse(json_post_curl)
    req_type, updated = classify(obj)
    assert req_type == RequestType.JSON_REQUEST
    assert updated.data_type == "json"


def test_classify_json_by_body_fallback():
    """JSON body with wrong Content-Type is still classified as JSON."""
    from curl2scrapy.models import CurlObject
    obj = CurlObject(
        url="https://example.com", method="POST",
        headers={"Content-Type": "text/plain"},
        cookies={}, body='{"a": 1}', raw_curl="",
        content_type="text/plain", data_type=None,
        form_fields={}, query_params={},
        is_https=True, has_auth=False,
    )
    req_type, updated = classify(obj)
    assert req_type == RequestType.JSON_REQUEST
    assert updated.data_type == "json"


def test_classify_form_by_content_type(form_post_curl):
    obj = parse(form_post_curl)
    req_type, updated = classify(obj)
    assert req_type == RequestType.FORM_REQUEST
    assert updated.data_type == "form"


def test_classify_multipart(multipart_curl):
    obj = parse(multipart_curl)
    req_type, updated = classify(obj)
    assert req_type == RequestType.MULTIPART
    assert updated.data_type == "multipart"


def test_classify_raw_body():
    curl = "curl 'https://example.com' --data 'raw text payload'"
    obj = parse(curl)
    req_type, updated = classify(obj)
    assert req_type == RequestType.REQUEST
    assert updated.data_type == "raw"


def test_classify_get_with_body():
    """Explicit GET with body stays REQUEST, not overridden."""
    curl = "curl -X GET 'https://example.com' --data 'foo=bar'"
    obj = parse(curl)
    req_type, updated = classify(obj)
    assert updated.method == "GET"
    assert req_type == RequestType.REQUEST
