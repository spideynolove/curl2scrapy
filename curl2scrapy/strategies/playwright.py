from __future__ import annotations

import importlib.util

from curl2scrapy.strategies.scrapy_std import ScrapyStdStrategy

_PLAYWRIGHT_SETTINGS = (
    '"TWISTED_REACTOR": "twisted.internet.asyncioreactor.AsyncioSelectorReactor",'
    '"DOWNLOAD_HANDLERS": {'
    '"https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",'
    '"http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler"'
    '},'
)


class PlaywrightStrategy(ScrapyStdStrategy):
    name = "playwright"
    _extra_settings = _PLAYWRIGHT_SETTINGS

    def can_run(self) -> bool:
        return importlib.util.find_spec("scrapy_playwright") is not None
