from __future__ import annotations

import argparse
import sys
from pathlib import Path

from curl2scrapy.classifier import classify
from curl2scrapy.codegen import generate
from curl2scrapy.diagnostics import DiagnosticReport
from curl2scrapy.models import ExecutionContext, StrategyResult
from curl2scrapy.parser import parse
from curl2scrapy.scaffold import write_scaffold
from curl2scrapy.strategies.impersonate import ImpersonateStrategy
from curl2scrapy.strategies.playwright import PlaywrightStrategy
from curl2scrapy.strategies.requests_lib import RequestsLibStrategy
from curl2scrapy.strategies.requests_norm import RequestsNormStrategy
from curl2scrapy.strategies.scrapy_std import ScrapyStdStrategy
from curl2scrapy.validator import Validator

_STRATEGY_MAP = {
    "requests": RequestsLibStrategy,
    "requests_norm": RequestsNormStrategy,
    "scrapy": ScrapyStdStrategy,
    "impersonate": ImpersonateStrategy,
    "playwright": PlaywrightStrategy,
}

_DEFAULT_STRATEGIES = [
    RequestsLibStrategy(),
    RequestsNormStrategy(),
    ScrapyStdStrategy(),
    ImpersonateStrategy(),
    PlaywrightStrategy(),
]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="curl2scrapy",
        description="Convert a cURL command to Scrapy request code.",
    )
    p.add_argument(
        "curl_command", nargs="?",
        help="cURL command string (reads stdin if omitted)",
    )
    p.add_argument("--scaffold", metavar="DIR", help="Generate a full Scrapy project in DIR")
    p.add_argument(
        "--strategy",
        choices=list(_STRATEGY_MAP.keys()),
        help="Force a specific strategy",
    )
    p.add_argument("--dry-run", action="store_true", help="Parse + classify only, no validation")
    p.add_argument("--output", choices=["yaml", "json"], default="yaml", help="Diagnostic output format")
    p.add_argument("--proxy", metavar="URL", help="Proxy URL for validation requests")
    p.add_argument("--no-cache", action="store_true", help="Skip cached results")
    p.add_argument("--no-validate", action="store_true", help="Skip validation, emit code immediately")
    p.add_argument("--timeout", type=int, default=None, help="Override strategy timeouts (seconds)")
    p.add_argument("--verbose", action="store_true", help="Show per-strategy attempt details")
    return p


def run(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    curl_text = args.curl_command
    if curl_text is None:
        curl_text = sys.stdin.read().strip()

    curl_obj = parse(curl_text)
    req_type, curl_obj = classify(curl_obj)

    if args.dry_run:
        print(f"URL:       {curl_obj.url}")
        print(f"Method:    {curl_obj.method}")
        print(f"RequestType: {req_type}")
        print(f"data_type: {curl_obj.data_type}")
        print(f"has_auth:  {curl_obj.has_auth}")
        print(f"is_https:  {curl_obj.is_https}")
        return

    if args.no_validate:
        dummy = StrategyResult(
            strategy="requests", status_code=None, success=True,
            is_blocked=False, block_reason=None, response_length=None,
            response_title=None, response_hash=None,
            final_url=None, redirect_chain=None, error=None,
        )
        print(generate(curl_obj, req_type, dummy))
        return

    ctx = ExecutionContext(
        timeout=args.timeout or 10,
        proxy=args.proxy,
    )

    strategies = _DEFAULT_STRATEGIES
    if args.strategy:
        cls = _STRATEGY_MAP[args.strategy]
        strategies = [cls()]

    validator = Validator(strategies, use_cache=not args.no_cache)
    winner, results = validator.run(curl_obj, ctx, force_strategy=args.strategy)

    if winner:
        code = generate(curl_obj, req_type, winner)
        print(code)

        if args.verbose:
            for r in results:
                status = "OK" if r.success else "FAIL"
                print(f"  [{status}] {r.strategy}: {r.status_code}", file=sys.stderr)

        if args.scaffold:
            write_scaffold(curl_obj, req_type, winner, Path(args.scaffold))
            print(f"\n# Scrapy project written to: {args.scaffold}", file=sys.stderr)
    else:
        report = DiagnosticReport(results)
        output = report.to_json() if args.output == "json" else report.to_yaml()
        print(output, file=sys.stderr)
        sys.exit(1)


def main() -> None:
    run()
