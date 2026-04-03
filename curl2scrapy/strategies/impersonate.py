from __future__ import annotations

import importlib.util

from curl2scrapy.strategies.scrapy_std import ScrapyStdStrategy


class ImpersonateStrategy(ScrapyStdStrategy):
    name = "impersonate"
    _extra_settings = (
        '"DOWNLOADER_MIDDLEWARES": '
        '{"scrapy_impersonate.ImpersonateMiddleware": 100},'
        '"IMPERSONATE_BROWSER": "chrome124",'
    )

    def can_run(self) -> bool:
        return importlib.util.find_spec("scrapy_impersonate") is not None
