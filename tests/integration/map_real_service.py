"""Explicit live interactive-map smoke check. Never included in offline suites."""
import argparse
from datetime import datetime, timezone
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def observe(page, base, provider, host):
    requests, responses, failures = [], [], []

    def requested(request):
        if urlsplit(request.url).hostname == host:
            headers = request.all_headers()
            requests.append(dict(referer=headers.get("referer"), cache=headers.get("cache-control"),
                                 pragma=headers.get("pragma")))

    def received(response):
        if urlsplit(response.url).hostname == host:
            responses.append(dict(status=response.status, mime=response.headers.get("content-type"),
                                  cache=response.headers.get("cache-control")))

    def failed(request):
        if urlsplit(request.url).hostname == host:
            failures.append(request.failure)

    # Passive listeners only. Routing would disable normal HTTP caching.
    page.on("request", requested)
    page.on("response", received)
    page.on("requestfailed", failed)
    select = page.locator(".map-online-controls select")
    select.select_option(provider)
    page.locator("#mapFrame").scroll_into_view_if_needed()
    credit = page.locator(".map-online-credit")
    expect(credit).to_be_in_viewport()
    expect(credit).to_contain_text("OpenStreetMap" if provider == "osm" else "NASA GIBS")
    page.wait_for_function("""() => /已加载|部分在线|失败或超时|过多/.test(onlineMap.getStatus())""",
                           timeout=20000)
    message = page.evaluate("onlineMap.getStatus()")
    select.select_option("")
    expect(credit).to_be_hidden()
    assert requests and all(r["referer"] == base and "no-cache" not in (r["cache"] or "")
                            and "no-cache" not in (r["pragma"] or "") for r in requests), requests
    report = dict(provider=provider, count=len(requests), responses=responses, failures=failures,
                  message=message, referer_verified=True)
    report["ok"] = (len(requests) == len(responses) and "已加载" in message and not failures
                    and all(r["status"] == 200 and (r["mime"] or "").startswith("image/") for r in responses))
    return report


def run(root, executable, providers):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(root.resolve()))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/"
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=executable)
                page = browser.new_page(viewport={"width": 390, "height": 844})
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(base + "index.html?country=JPN&mapProjection=equirect&mapCenter=139.75,35.68&mapZoom=256")
                expect(page.locator("#facilityStatus")).to_contain_text("筛选结果", timeout=30000)
                hosts = {"osm": "tile.openstreetmap.org", "gibs": "gibs.earthdata.nasa.gov"}
                checks = [observe(page, base, key, hosts[key]) for key in providers]
                page.locator("#facilitySearch").fill("Haneda")
                expect(page.locator("#facilityResults li button").first).to_contain_text("Haneda", ignore_case=True)
                print(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(), browser=browser.version,
                                      results=checks, errors=errors), ensure_ascii=False, indent=2))
                browser.close()
                assert not errors and all(item["ok"] for item in checks)
        finally:
            server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--executable", default=os.environ.get("MAP_BROWSER_EXECUTABLE"))
    parser.add_argument("--live", required=True, choices=["osm", "gibs", "both"])
    args = parser.parse_args()
    run(args.root, args.executable, ["osm", "gibs"] if args.live == "both" else [args.live])
