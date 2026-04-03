from __future__ import annotations

import dataclasses
import json

from curl2scrapy.models import CurlObject, RequestType


def classify(curl_obj: CurlObject) -> tuple[RequestType, CurlObject]:
    """Return (RequestType, updated CurlObject with data_type set)."""
    data_type, req_type = _detect(curl_obj)
    updated = dataclasses.replace(curl_obj, data_type=data_type)
    return req_type, updated


def _detect(obj: CurlObject) -> tuple[str | None, RequestType]:
    # Multipart: -F / --form flags present
    if obj.form_fields:
        return "multipart", RequestType.MULTIPART

    ct = (obj.content_type or "").lower()

    # JSON: explicit Content-Type
    if "application/json" in ct:
        return "json", RequestType.JSON_REQUEST

    # Form: explicit Content-Type
    if "application/x-www-form-urlencoded" in ct:
        return "form", RequestType.FORM_REQUEST

    # JSON: body is valid JSON (fallback)
    if obj.body:
        try:
            json.loads(obj.body)
            return "json", RequestType.JSON_REQUEST
        except (ValueError, TypeError):
            pass

    # Raw body
    if obj.body:
        return "raw", RequestType.REQUEST

    # No body → plain GET/POST Request
    return None, RequestType.REQUEST
