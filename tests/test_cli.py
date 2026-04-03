import pytest
from unittest.mock import patch, MagicMock
from curl2scrapy.cli import build_parser, run


def test_parser_accepts_curl_arg():
    parser = build_parser()
    args = parser.parse_args(["curl 'https://example.com'"])
    assert args.curl_command == "curl 'https://example.com'"


def test_parser_dry_run_flag():
    parser = build_parser()
    args = parser.parse_args(["curl 'https://example.com'", "--dry-run"])
    assert args.dry_run is True


def test_parser_no_validate_flag():
    parser = build_parser()
    args = parser.parse_args(["curl 'https://example.com'", "--no-validate"])
    assert args.no_validate is True


def test_parser_strategy_flag():
    parser = build_parser()
    args = parser.parse_args(["curl 'https://example.com'", "--strategy", "scrapy"])
    assert args.strategy == "scrapy"


def test_parser_scaffold_flag(tmp_path):
    parser = build_parser()
    args = parser.parse_args(["curl 'https://example.com'", "--scaffold", str(tmp_path)])
    assert args.scaffold == str(tmp_path)


def test_dry_run_prints_classification(capsys):
    run(["curl 'https://httpbin.org/get' -H 'Accept: application/json'", "--dry-run"])
    captured = capsys.readouterr()
    assert "RequestType" in captured.out or "GET" in captured.out


def test_no_validate_emits_code(capsys):
    run(["curl 'https://httpbin.org/get'", "--no-validate"])
    captured = capsys.readouterr()
    assert "from scrapy import Request" in captured.out
    assert "fetch(request)" in captured.out


def test_full_run_with_successful_strategy(capsys, simple_get_curl):
    mock_result = MagicMock()
    mock_result.success = True
    mock_result.strategy = "requests"
    mock_result.status_code = 200
    mock_result.is_blocked = False
    mock_result.block_reason = None
    mock_result.response_length = 500
    mock_result.response_title = None
    mock_result.response_hash = "abc"
    mock_result.final_url = "https://httpbin.org/get"
    mock_result.redirect_chain = None
    mock_result.error = None

    with patch("curl2scrapy.cli.Validator") as MockValidator:
        instance = MockValidator.return_value
        instance.run.return_value = (mock_result, [mock_result])
        run([simple_get_curl])

    captured = capsys.readouterr()
    assert "from scrapy import Request" in captured.out
