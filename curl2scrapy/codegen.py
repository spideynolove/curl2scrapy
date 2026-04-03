from __future__ import annotations

import json

from curl2scrapy.models import CurlObject, RequestType, StrategyResult


def generate(curl_obj: CurlObject, req_type: RequestType, result: StrategyResult) -> str:
    if result.strategy == "impersonate":
        return _gen_impersonate(curl_obj, req_type)
    if result.strategy == "playwright":
        return _gen_playwright(curl_obj, req_type)
    return _gen_standard(curl_obj, req_type)


def _imports(req_type: RequestType) -> str:
    if req_type == RequestType.JSON_REQUEST:
        return "from scrapy.http import JsonRequest"
    if req_type in (RequestType.FORM_REQUEST, RequestType.MULTIPART):
        return "from scrapy import FormRequest"
    return "from scrapy import Request"


def _gen_standard(curl_obj: CurlObject, req_type: RequestType) -> str:
    lines = [_imports(req_type), "", f"url = {curl_obj.url!r}"]

    if curl_obj.headers:
        lines.append(f"\nheaders = {json.dumps(curl_obj.headers, indent=4)}")

    if curl_obj.cookies:
        lines.append(f"\ncookies = {json.dumps(curl_obj.cookies, indent=4)}")

    req_class = req_type.value if req_type != RequestType.MULTIPART else "FormRequest"
    args = [f"    url=url", f"    method={curl_obj.method!r}", "    dont_filter=True"]

    if curl_obj.cookies:
        args.append("    cookies=cookies")
    if curl_obj.headers:
        args.append("    headers=headers")
    if req_type == RequestType.JSON_REQUEST and curl_obj.body:
        lines.append(f"\ndata = {curl_obj.body}")
        args.append("    data=data")
    elif req_type == RequestType.FORM_REQUEST and curl_obj.body:
        pairs = [p.split("=", 1) for p in curl_obj.body.split("&") if "=" in p]
        formdata = {k: v for k, v in pairs}
        lines.append(f"\nformdata = {json.dumps(formdata, indent=4)}")
        args.append("    formdata=formdata")
    elif req_type == RequestType.MULTIPART and curl_obj.form_fields:
        lines.append(f"\nformdata = {json.dumps(curl_obj.form_fields, indent=4)}")
        args.append("    formdata=formdata")
    elif curl_obj.body:
        lines.append(f"\nbody = {curl_obj.body!r}")
        args.append("    body=body")

    args_str = ",\n".join(args)
    lines.append(f"\nrequest = {req_class}(\n{args_str},\n)")
    lines.append("\nfetch(request)")
    return "\n".join(lines)


def _gen_impersonate(curl_obj: CurlObject, req_type: RequestType) -> str:
    base = _gen_standard(curl_obj, req_type)
    comment = (
        "# Add to settings.py:\n"
        '# DOWNLOADER_MIDDLEWARES = {"scrapy_impersonate.ImpersonateMiddleware": 100}\n'
        '# IMPERSONATE_BROWSER = "chrome124"\n'
    )
    base = base.replace(
        "    dont_filter=True",
        '    dont_filter=True,\n    meta={"impersonate": "chrome124"}',
    )
    return comment + "\n" + base


def _gen_playwright(curl_obj: CurlObject, req_type: RequestType) -> str:
    base = _gen_standard(curl_obj, req_type)
    comment = (
        "# Add to settings.py:\n"
        '# TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"\n'
        '# DOWNLOAD_HANDLERS = {\n'
        '#   "https": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",\n'
        '#   "http": "scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler",\n'
        '# }\n'
    )
    base = base.replace(
        "    dont_filter=True",
        '    dont_filter=True,\n    meta={"playwright": True, "playwright_include_page": False}',
    )
    return comment + "\n" + base
