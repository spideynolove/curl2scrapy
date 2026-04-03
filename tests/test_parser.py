import pytest
from curl2scrapy.parser import parse
from curl2scrapy.models import CurlObject


def test_parse_simple_get(simple_get_curl):
    obj = parse(simple_get_curl)
    assert obj.url == "https://httpbin.org/get"
    assert obj.method == "GET"
    assert obj.headers == {"Accept": "application/json"}
    assert obj.cookies == {}
    assert obj.body is None
    assert obj.is_https is True
    assert obj.has_auth is False
    assert obj.raw_curl == simple_get_curl


def test_parse_json_post(json_post_curl):
    obj = parse(json_post_curl)
    assert obj.url == "https://httpbin.org/post"
    assert obj.method == "POST"
    assert obj.body == '{"key": "value"}'
    assert obj.content_type == "application/json"


def test_parse_form_post(form_post_curl):
    obj = parse(form_post_curl)
    assert obj.method == "POST"
    assert obj.body == "username=admin&password=secret"
    assert obj.content_type == "application/x-www-form-urlencoded"


def test_parse_multipart(multipart_curl):
    obj = parse(multipart_curl)
    assert obj.method == "POST"
    assert obj.form_fields == {"name": "test", "file": "@/tmp/test.txt"}
    assert obj.body is None


def test_parse_auth(authed_curl):
    obj = parse(authed_curl)
    assert obj.has_auth is True
    assert obj.cookies == {"session": "xyz", "csrftoken": "abc"}
    assert "Cookie" not in obj.headers
    assert "cookie" not in obj.headers


def test_parse_infers_post_from_data():
    curl = "curl 'https://example.com' --data 'foo=bar'"
    obj = parse(curl)
    assert obj.method == "POST"


def test_parse_respects_explicit_get_with_data():
    curl = "curl 'https://example.com' -X GET --data 'foo=bar'"
    obj = parse(curl)
    assert obj.method == "GET"


def test_parse_strips_clean_flags():
    curl = "curl -L 'https://example.com' --location -H 'Accept: */*'"
    obj = parse(curl)
    assert obj.url == "https://example.com"
    assert obj.headers == {"Accept": "*/*"}


def test_parse_query_params():
    curl = "curl 'https://example.com/search?q=scrapy&page=1'"
    obj = parse(curl)
    assert obj.query_params == {"q": "scrapy", "page": "1"}


def test_parse_line_continuation():
    curl = "curl 'https://example.com' \\\n  -H 'Accept: application/json'"
    obj = parse(curl)
    assert obj.headers == {"Accept": "application/json"}


def test_parse_data_type_is_none():
    """Parser sets data_type=None; classifier fills it."""
    obj = parse("curl 'https://example.com' --data '{}'")
    assert obj.data_type is None
