from curl2scrapy.strategies.impersonate import ImpersonateStrategy
from curl2scrapy.strategies.playwright import PlaywrightStrategy


def test_impersonate_name():
    assert ImpersonateStrategy().name == "impersonate"


def test_playwright_name():
    assert PlaywrightStrategy().name == "playwright"


def test_impersonate_can_run_returns_bool():
    result = ImpersonateStrategy().can_run()
    assert isinstance(result, bool)


def test_playwright_can_run_returns_bool():
    result = PlaywrightStrategy().can_run()
    assert isinstance(result, bool)
