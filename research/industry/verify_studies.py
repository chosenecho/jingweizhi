"""Round-trip eight real file-mode studies via a clean second browser context."""
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]).resolve()
index = (root / "index.html").as_uri()
data = json.loads((root / "data.js").read_text("utf-8").split("=", 1)[1][:-1])

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(offline=True)
    page.set_default_timeout(9000)
    expected = {}
    for topic in data["domains"]:
        page.goto(index + "?domain=" + topic["id"] + "&y=2024&a=DEU&b=FRA&view=country")
        page.click("#pair>summary")
        page.click("#compare")
        page.wait_for_selector("#exportCompare:enabled")
        query = parse_qs(urlparse(page.url).query)
        keys = [topic["keys"][0], *query["joint"][0].split(",")]
        assert 2 <= len(keys) <= 5 and set(keys).issubset(topic["keys"])
        assert all("2024" in data["metrics"][k]["years"] for k in keys)
        assert page.input_value("#compareMetric") == keys[0]
        name = topic["label"]
        expected[name] = keys
        page.fill("#studyName", name)
        page.fill("#studyNotes", name + " 核对原始口径")
        page.click("#studySave")
        page.wait_for_function("n=>document.querySelectorAll('#studyList [data-action=open]').length===n",
                               arg=len(expected))
    with page.expect_download() as download:
        page.click("#studyExport")
    backup = download.value.path().read_bytes()
    saved = json.loads(backup.decode("utf-8-sig"))["studies"]
    assert len(saved) == len(expected) == 8
    for item in saved:
        assert item["metrics"] == expected[item["name"]]
        assert item["ids"] == ["DEU", "FRA"] and str(item["year"]) == "2024"
        assert item["notes"] == item["name"] + " 核对原始口径"
        for source in item["sources"]:
            assert source["sha"] == data["metrics"][source["key"]]["source"]["sha"]
    page.context.close()
    page = browser.new_page(offline=True)
    page.set_default_timeout(9000)
    page.goto((root / "site/compare.html").as_uri())
    assert not page.locator("#studyList [data-action=open]").count()
    page.set_input_files("#studyImport", dict(name="studies.json", mimeType="application/json", buffer=backup))
    page.wait_for_function("()=>document.querySelectorAll('#studyList [data-action=open]').length===8")
    for name, keys in expected.items():
        entry = page.locator("#studyList li").filter(has_text=name+" 核对原始口径")
        entry.locator("[data-action=open]").click()
        assert page.input_value("#compareMetric") == keys[0] and page.input_value("#year") == "2024"
        query = parse_qs(urlparse(page.url).query)
        assert query["joint"][0].split(",") == keys[1:] and query["ids"] == ["DEU,FRA"]
        print(name, "restored", len(keys))
    browser.close()
