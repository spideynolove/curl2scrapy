import pytest
from pathlib import Path
from curl2scrapy.scaffold import write_scaffold
from curl2scrapy.models import StrategyResult
from curl2scrapy.parser import parse
from curl2scrapy.classifier import classify


def _make_result(strategy="requests"):
    return StrategyResult(
        strategy=strategy, status_code=200, success=True,
        is_blocked=False, block_reason=None, response_length=500,
        response_title=None, response_hash="abc",
        final_url="https://httpbin.org/get", redirect_chain=None, error=None,
    )


def test_scaffold_creates_expected_files(tmp_path, simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    write_scaffold(updated, req_type, _make_result(), tmp_path)

    assert (tmp_path / "scrapy.cfg").exists()
    assert (tmp_path / ".env").exists()
    project_dir = tmp_path / "curl_project"
    assert project_dir.exists()
    assert (project_dir / "settings.py").exists()
    assert (project_dir / "spiders" / "curl_spider.py").exists()
    assert (project_dir / "items.py").exists()
    assert (project_dir / "pipelines.py").exists()


def test_scaffold_settings_has_dotenv(tmp_path, simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    write_scaffold(updated, req_type, _make_result(), tmp_path)
    settings = (tmp_path / "curl_project" / "settings.py").read_text()
    assert "load_dotenv" in settings
    assert "HTTP_PROXY" in settings
    assert "USER_AGENT" in settings


def test_scaffold_env_has_stubs(tmp_path, simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    write_scaffold(updated, req_type, _make_result(), tmp_path)
    env = (tmp_path / ".env").read_text()
    assert "PROXY=" in env
    assert "USER_AGENT=" in env


def test_scaffold_spider_contains_url(tmp_path, simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    write_scaffold(updated, req_type, _make_result(), tmp_path)
    spider = (tmp_path / "curl_project" / "spiders" / "curl_spider.py").read_text()
    assert "httpbin.org/get" in spider


def test_scaffold_impersonate_settings(tmp_path, simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    write_scaffold(updated, req_type, _make_result("impersonate"), tmp_path)
    settings = (tmp_path / "curl_project" / "settings.py").read_text()
    assert "ImpersonateMiddleware" in settings


def test_scaffold_playwright_settings(tmp_path, simple_get_curl):
    obj = parse(simple_get_curl)
    req_type, updated = classify(obj)
    write_scaffold(updated, req_type, _make_result("playwright"), tmp_path)
    settings = (tmp_path / "curl_project" / "settings.py").read_text()
    assert "TWISTED_REACTOR" in settings or "playwright" in settings.lower()
