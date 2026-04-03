from __future__ import annotations

from pathlib import Path

from curl2scrapy.codegen import generate
from curl2scrapy.models import CurlObject, RequestType, StrategyResult

_PROJECT_NAME = "curl_project"


def write_scaffold(
    curl_obj: CurlObject,
    req_type: RequestType,
    result: StrategyResult,
    output_dir: Path,
) -> None:
    output_dir = Path(output_dir)
    project_dir = output_dir / _PROJECT_NAME
    spiders_dir = project_dir / "spiders"
    spiders_dir.mkdir(parents=True, exist_ok=True)

    _write(output_dir / "scrapy.cfg", _SCRAPY_CFG)
    _write(output_dir / ".env", _ENV_STUB)
    _write(project_dir / "__init__.py", "")
    _write(project_dir / "items.py", _ITEMS_PY)
    _write(project_dir / "middlewares.py", _MIDDLEWARES_PY)
    _write(project_dir / "pipelines.py", _PIPELINES_PY)
    _write(project_dir / "settings.py", _build_settings(result.strategy))
    _write(spiders_dir / "__init__.py", "")
    _write(spiders_dir / "curl_spider.py", _build_spider(curl_obj, req_type, result))


def _write(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def _build_spider(curl_obj: CurlObject, req_type: RequestType, result: StrategyResult) -> str:
    code = generate(curl_obj, req_type, result)
    indented = "\n".join("        " + line for line in code.splitlines())
    return f'''import scrapy
from scrapy import Request, FormRequest
from scrapy.http import JsonRequest


class CurlSpider(scrapy.Spider):
    name = "curl_spider"

    def start_requests(self):
{indented}
        yield request

    def parse(self, response):
        # TODO: extract data from response
        yield {{"url": response.url, "status": response.status}}
'''


def _build_settings(strategy: str) -> str:
    extra = ""
    if strategy == "impersonate":
        extra = (
            '\nDOWNLOADER_MIDDLEWARES = {\n'
            '    "scrapy_impersonate.ImpersonateMiddleware": 100,\n'
            '}\n'
            'IMPERSONATE_BROWSER = "chrome124"\n'
        )
    elif strategy == "playwright":
        extra = (
            '\nTWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"\n'
            'DOWNLOAD_HANDLERS = {\n'
            '    "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",\n'
            '    "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",\n'
            '}\n'
        )
    return _SETTINGS_PY_BASE + extra


_SCRAPY_CFG = """\
[settings]
default = curl_project.settings

[deploy]
project = curl_project
"""

_ENV_STUB = """\
PROXY=
USER_AGENT=
"""

_ITEMS_PY = """\
import scrapy

class CurlItem(scrapy.Item):
    url = scrapy.Field()
    status = scrapy.Field()
    data = scrapy.Field()
"""

_MIDDLEWARES_PY = "# Add custom middlewares here\n"

_PIPELINES_PY = """\
class CurlPipeline:
    def process_item(self, item, spider):
        return item
"""

_SETTINGS_PY_BASE = """\
import os
from dotenv import load_dotenv

load_dotenv()

BOT_NAME = "curl_project"
SPIDER_MODULES = ["curl_project.spiders"]
NEWSPIDER_MODULE = "curl_project.spiders"

HTTP_PROXY = os.getenv("PROXY")
USER_AGENT = os.getenv("USER_AGENT", (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
))

ROBOTSTXT_OBEY = False
HTTPCACHE_ENABLED = False
LOG_LEVEL = "INFO"
"""
