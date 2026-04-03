import pytest


@pytest.fixture
def simple_get_curl():
    return "curl 'https://httpbin.org/get' -H 'Accept: application/json'"


@pytest.fixture
def json_post_curl():
    return (
        "curl 'https://httpbin.org/post' "
        "-X POST "
        "-H 'Content-Type: application/json' "
        "--data '{\"key\": \"value\"}'"
    )


@pytest.fixture
def form_post_curl():
    return (
        "curl 'https://httpbin.org/post' "
        "-X POST "
        "-H 'Content-Type: application/x-www-form-urlencoded' "
        "--data 'username=admin&password=secret'"
    )


@pytest.fixture
def multipart_curl():
    return (
        "curl 'https://httpbin.org/post' "
        "-F 'name=test' "
        "-F 'file=@/tmp/test.txt'"
    )


@pytest.fixture
def authed_curl():
    return (
        "curl 'https://api.example.com/data' "
        "-H 'Authorization: Bearer tok_abc123' "
        "-H 'Cookie: session=xyz; csrftoken=abc'"
    )


@pytest.fixture
def default_ctx():
    from curl2scrapy.models import ExecutionContext
    return ExecutionContext()


@pytest.fixture
def simple_curl_obj():
    from curl2scrapy.models import CurlObject
    return CurlObject(
        url="https://httpbin.org/get",
        method="GET",
        headers={"Accept": "application/json"},
        cookies={},
        body=None,
        raw_curl="curl 'https://httpbin.org/get' -H 'Accept: application/json'",
        content_type=None,
        data_type=None,
        form_fields={},
        query_params={},
        is_https=True,
        has_auth=False,
    )
