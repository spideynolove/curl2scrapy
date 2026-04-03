from __future__ import annotations

import shlex
from urllib.parse import urlparse, parse_qs

from curl2scrapy.models import CurlObject

_CLEAN_FLAGS = {"-L", "--location", "--compressed", "--insecure", "-k", "--silent", "-s"}
_HEADER_FLAGS = {"-H", "--header"}
_METHOD_FLAGS = {"-X", "--request"}
_DATA_FLAGS = {"--data", "-d", "--data-binary", "--data-raw", "--data-urlencode"}
_FORM_FLAGS = {"-F", "--form"}


def parse(curl_text: str) -> CurlObject:
    # Normalize line continuations
    normalized = curl_text.replace("\\\n", " ").replace("\\\r\n", " ")
    try:
        tokens = shlex.split(normalized)
    except ValueError:
        # Fallback: strip backslashes and retry
        tokens = shlex.split(normalized.replace("\\", ""))

    url: str | None = None
    explicit_method: str | None = None
    headers: dict[str, str] = {}
    body: str | None = None
    form_fields: dict[str, str] = {}

    i = 1  # skip "curl"
    while i < len(tokens):
        tok = tokens[i]

        if tok in _CLEAN_FLAGS:
            i += 1

        elif tok in _HEADER_FLAGS and i + 1 < len(tokens):
            raw = tokens[i + 1]
            key, _, value = raw.partition(":")
            headers[key.strip()] = value.strip()
            i += 2

        elif tok in _METHOD_FLAGS and i + 1 < len(tokens):
            explicit_method = tokens[i + 1].upper()
            i += 2

        elif tok in _DATA_FLAGS and i + 1 < len(tokens):
            body = tokens[i + 1]
            i += 2

        elif tok in _FORM_FLAGS and i + 1 < len(tokens):
            raw = tokens[i + 1]
            k, _, v = raw.partition("=")
            form_fields[k.strip()] = v.strip()
            i += 2

        elif not tok.startswith("-") and url is None:
            url = tok
            i += 1

        else:
            i += 1

    if url is None:
        raise ValueError("No URL found in cURL command")

    # Infer method
    if explicit_method is not None:
        method = explicit_method
    elif body or form_fields:
        method = "POST"
    else:
        method = "GET"

    # Extract cookies from Cookie header (case-insensitive), avoiding double-pop bug
    cookie_header = headers.pop("Cookie", None) or headers.pop("cookie", None)
    cookies: dict[str, str] = {}
    if cookie_header:
        for part in cookie_header.split(";"):
            k, _, v = part.strip().partition("=")
            if k:
                cookies[k.strip()] = v.strip()

    # Parse query params
    parsed_url = urlparse(url)
    query_params = {k: v[0] for k, v in parse_qs(parsed_url.query).items()}

    # Content-Type
    content_type = headers.get("Content-Type") or headers.get("content-type")

    # has_auth: Authorization header or any cookies present
    has_auth = (
        "Authorization" in headers
        or "authorization" in headers
        or bool(cookies)
    )

    return CurlObject(
        url=url,
        method=method,
        headers=headers,
        cookies=cookies,
        body=body,
        raw_curl=curl_text,
        content_type=content_type,
        data_type=None,         # classifier sets this
        form_fields=form_fields,
        query_params=query_params,
        is_https=parsed_url.scheme in ("https", "wss"),
        has_auth=has_auth,
    )
