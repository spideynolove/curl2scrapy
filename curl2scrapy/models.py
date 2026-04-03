from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Literal


class RequestType(Enum):
    REQUEST = "Request"
    FORM_REQUEST = "FormRequest"
    JSON_REQUEST = "JsonRequest"
    MULTIPART = "MULTIPART"


@dataclass
class CurlObject:
    url: str
    method: str
    headers: dict[str, str]
    cookies: dict[str, str]
    body: str | None
    raw_curl: str
    content_type: str | None
    data_type: Literal["json", "form", "raw", "multipart", None]
    form_fields: dict[str, str]
    query_params: dict[str, str]
    is_https: bool
    has_auth: bool


@dataclass
class ExecutionContext:
    timeout: int = 10
    follow_redirects: bool = True
    verify_ssl: bool = True
    proxy: str | None = None
    retries: int = 1


@dataclass
class StrategyResult:
    strategy: str
    status_code: int | None
    success: bool
    is_blocked: bool
    block_reason: str | None
    response_length: int | None
    response_title: str | None
    response_hash: str | None
    final_url: str | None
    redirect_chain: list[str] | None
    error: str | None
