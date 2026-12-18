"""Exercise the new data paths, including non-spatial objects, in both delivery modes."""
import csv
import io
import json
import os
import sys
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode

from map_views_browser import Handler
from playwright.sync_api import expect, sync_playwright


def check_relation_pages(page):
    panel = page.locator(".platform-relations")
    panel.locator("summary").click()
    search = panel.get_by_role("searchbox", name="搜索关系")
    previous = panel.get_by_role("button", name="关系上一页")
    following = panel.get_by_role("button", name="关系下一页")
    status = panel.get_by_role("status")
    results = panel.locator("#mapRelationResults")
    items = results.locator("li")
    expected = page.evaluate("""() => MAP_PLATFORM_INDEX.relations
        .filter(r => r.id.startsWith('trade:USA:'))
        .map(r => [r.id, r.source_url])""")
    assert len(expected) == len({row[0] for row in expected}) == 201

    def read_page(number):
        start = (number - 1) * 100
        rows = expected[start:start + 100]
        expect(status).to_contain_text(f"共 201 条，第 {number} / 3 页")
        expect(results).to_have_attribute("start", str(start + 1))
        expect(items).to_have_count(len(rows))
        actual = items.evaluate_all("""items => items.map(li =>
            [li.dataset.relationId, li.querySelector('a').getAttribute('href')])""")
        assert actual == rows, number
        return actual

    search.fill("trade:USA:")
    expect(previous).to_be_disabled()
    seen = read_page(1)
    results.evaluate("el => el.scrollTop = el.scrollHeight")
    search.press("Tab")
    expect(following).to_be_focused()
    page.keyboard.press("Enter")
    seen.extend(read_page(2))
    assert results.evaluate("el => el.scrollTop") == 0
    page.keyboard.press("Space")
    seen.extend(read_page(3))
    assert seen == expected
    expect(following).to_be_disabled()
    expect(previous).to_be_focused()
    page.keyboard.press("Enter")
    read_page(2)
    previous.click()
    read_page(1)
    expect(previous).to_be_disabled()
    expect(following).to_be_focused()
    following.click()
    search.fill("trade:USA:missing")
    expect(items).to_have_count(0)
    expect(status).to_contain_text("0 条符合条件")
    expect(previous).to_be_disabled()
    expect(following).to_be_disabled()
    search.fill("trade:USA:")
    read_page(1)
    following.click()
    search.fill("trade:USA:CAN:2025")
    expect(status).to_contain_text("共 1 条，第 1 / 1 页")
    expect(previous).to_be_disabled()
    expect(following).to_be_disabled()
    expect(items).to_have_count(1)
    expect(items).to_have_attribute("data-relation-id", "trade:USA:CAN:2025")


def check(page, base):
    def visit(country, layer, key):
        params = urlencode(dict(country=country, layers=layer, object=key))
        page.goto(base + "index.html?" + params)
        expect(page.locator("#facilityStatus")).to_contain_text("个筛选结果", timeout=30000)
        details = page.locator("#facilityDetails")
        expect(details).to_contain_text(key)
        return details

    def export():
        with page.expect_download() as download:
            page.get_by_role("button", name="导出全部筛选结果 CSV", exact=True).click()
        rows = list(csv.DictReader(io.StringIO(download.value.path().read_text("utf-8-sig"))))
        assert rows and len(rows) == int(page.locator("#facilityStatus").inner_text().split()[0])
        assert all(not row["longitude"] and not row["latitude"] for row in rows)
        return {row["id"]: row for row in rows}

    details = visit("BGR", "军事基地", "crs_2024:86")
    expect(details).to_contain_text("训练场")
    expect(details).to_contain_text("历史资料")
    for name, label in [("technology", "科技产业统计"), ("digital", "数字通信统计"), ("landuse", "土地利用统计")]:
        key = "topic:" + name + ":BE10"
        details = visit("BEL", label, key)
        row = export()[key]
        assert row["source_url"].startswith("https://") and row["date"]
        assert json.loads(row["properties"])["source_id"] == "topic:" + name

    key = "topic:exports:CAN"
    details = visit("CAN", "双边货物贸易", key)
    fact = "USA → 目的地 CAN"
    expect(details).to_contain_text(fact)
    row = export()[key]
    reported = json.loads(row["properties"])["出口方明细"]
    assert reported["USA"][0] == "336518346659"
    check_relation_pages(page)
    expect(page.locator("#mapRelationResults")).to_contain_text(fact)
    details.locator('[data-view="profile"]').click()
    for target in ["directory", "globe", None]:
        panel = page.locator('[data-map-object="topic:exports:CAN"]')
        expect(panel).to_contain_text(fact, timeout=30000)
        expect(panel).to_contain_text("2025")
        if target:
            page.locator(f'[data-map-view="{target}"]').first.click()
    page.get_by_role("link", name="恢复二维地图原筛选").first.click()
    expect(page.locator("#facilityDetails")).to_contain_text(fact, timeout=30000)


def run(root):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(root))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("MAP_BROWSER_EXECUTABLE"))
                for offline in [False, True]:
                    base = root.as_uri() + "/" if offline else f"http://127.0.0.1:{server.server_port}/"
                    page = browser.new_page(offline=offline)
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.on("request", lambda r: errors.append(r.url) if not r.url.startswith((base, "data:", "blob:")) else None)
                    check(page, base)
                    assert not errors, errors
                    page.close()
                    print("v13 CSV, trade and view checks passed", "file" if offline else "HTTP", flush=True)
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
