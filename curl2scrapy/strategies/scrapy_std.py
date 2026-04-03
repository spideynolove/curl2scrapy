from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from curl2scrapy.diagnostics import detect_block, is_success
from curl2scrapy.models import CurlObject, ExecutionContext, StrategyResult
from curl2scrapy.strategies.base import Strategy

_SPIDER_TEMPLATE = textwrap.dedent("""\
    import scrapy
    import json

    class ValidationSpider(scrapy.Spider):
        name = "validation"
        custom_settings = {{
            "LOG_ENABLED": False,
            "ROBOTSTXT_OBEY": False,
            "DOWNLOAD_TIMEOUT": {timeout},
            "HTTPCACHE_ENABLED": False,
            {extra_settings}
        }}

        def start_requests(self):
            yield scrapy.Request(
                url={url!r},
                method={method!r},
                headers={headers!r},
                cookies={cookies!r},
                body={body!r},
                callback=self.parse,
                errback=self.errback,
                dont_filter=True,
            )

        def parse(self, response):
            data = {{
                "status_code": response.status,
                "url": str(response.url),
                "body_text": response.text[:5000],
                "body_length": len(response.body),
                "headers": {{k.decode(): v[0].decode() for k, v in response.headers.items()}},
                "redirect_chain": [str(u) for u in response.meta.get("redirect_urls", [])],
            }}
            print(json.dumps(data))

        def errback(self, failure):
            print(json.dumps({{"error": str(failure)}}))

    from scrapy.crawler import CrawlerProcess
    process = CrawlerProcess()
    process.crawl(ValidationSpider)
    process.start()
""")


class ScrapyStdStrategy(Strategy):
    name = "scrapy_std"
    _extra_settings = ""

    def can_run(self) -> bool:
        return importlib.util.find_spec("scrapy") is not None

    def attempt(self, curl_obj: CurlObject, ctx: ExecutionContext) -> StrategyResult:
        script = _SPIDER_TEMPLATE.format(
            timeout=ctx.timeout,
            url=curl_obj.url,
            method=curl_obj.method,
            headers=curl_obj.headers,
            cookies=curl_obj.cookies,
            body=curl_obj.body or "",
            extra_settings=self._extra_settings,
        )

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, prefix="curl2scrapy_"
        ) as f:
            f.write(script)
            script_path = f.name

        try:
            proc = subprocess.run(
                [sys.executable, script_path],
                capture_output=True,
                text=True,
                timeout=ctx.timeout + 5,
            )
        except subprocess.TimeoutExpired:
            return _error_result(self.name, "subprocess timed out")
        except Exception as exc:
            return _error_result(self.name, str(exc))
        finally:
            Path(script_path).unlink(missing_ok=True)

        if proc.returncode != 0 or not proc.stdout.strip():
            return _error_result(self.name, proc.stderr or "spider produced no output")

        try:
            data = json.loads(proc.stdout.strip())
        except json.JSONDecodeError:
            return _error_result(self.name, f"invalid JSON from spider: {proc.stdout[:200]}")

        if "error" in data:
            return _error_result(self.name, data["error"])

        return _build_result(self.name, data)


def _build_result(strategy_name: str, data: dict) -> StrategyResult:
    class _FakeResponse:
        status_code = data["status_code"]
        content = data["body_text"].encode()
        text = data["body_text"]
        headers = data["headers"]

    fake = _FakeResponse()
    blocked, block_reason = detect_block(fake)
    body_hash = hashlib.sha256(fake.content).hexdigest()
    title_m = re.search(r"<title[^>]*>(.*?)</title>", data["body_text"], re.IGNORECASE)
    title = title_m.group(1).strip() if title_m else None

    return StrategyResult(
        strategy=strategy_name,
        status_code=data["status_code"],
        success=is_success(fake),
        is_blocked=blocked,
        block_reason=block_reason,
        response_length=data["body_length"],
        response_title=title,
        response_hash=body_hash,
        final_url=data["url"],
        redirect_chain=data["redirect_chain"] or None,
        error=None,
    )


def _error_result(strategy_name: str, error: str) -> StrategyResult:
    return StrategyResult(
        strategy=strategy_name, status_code=None, success=False,
        is_blocked=False, block_reason=None, response_length=None,
        response_title=None, response_hash=None,
        final_url=None, redirect_chain=None, error=error,
    )
