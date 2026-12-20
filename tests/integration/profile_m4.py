"""Check generated judgments and file:// profile navigation against a built site."""
import os
from pathlib import Path
import runpy
import sys

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[2]


def check_evidence(site):
    api = runpy.run_path(str(ROOT / "web/profile/assessment.py"))
    read = api["read"]
    world = read(site, "nations.js")
    data = read(site, "strength-index.js")["data"]
    report = read(site, "profile-findings.js")
    assert report["records"]["KOR"]["2021"]["tech"]["reviewed"]
    assert report["records"]["MEX"]["2021"]["tech"]["direction"] == "low"
    assert "trend" not in report["records"]["KOR"]["2022"]
    assert len(report["records"]["KOR"]["2023"]["trend"]) == 3
    world["flags"].setdefault("KOR", {}).setdefault("NV.IND.MANF.ZS", {})["2022"] = "口径断点"
    world["flags"]["KOR"].setdefault("GB.XPD.RSDV.GD.ZS", {})["2021"] = "自建模型估算"
    revised = api["evidence"](world, data)
    assert "tech" not in revised["records"]["KOR"]["2021"]
    assert "trend" not in revised["records"]["KOR"]["2023"]
    assert not revised["records"]["MEX"]["2021"]["tech"]["reviewed"]
    assert len(revised["samples"]["2021"]["rows"]) == len(report["samples"]["2021"]["rows"]) - 1


def main(site):
    check_evidence(site)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("MAP_BROWSER_EXECUTABLE") or None)
        page = browser.new_page(offline=True, viewport={"width": 390, "height": 850})
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        base = (site / "profile.html").as_uri()
        page.goto(base + "?id=KOR&y=2021")
        expect(page.locator("#profileIdentity svg")).to_have_count(1)
        expect(page.locator("#profileIdentity")).to_contain_text("国土表面积")
        expect(page.locator(".domain-cards a")).to_have_count(8)
        expect(page.locator(".findings")).to_contain_text("相对优势")
        page.locator('[data-kind="structure"] summary').click()
        page.locator('.findings [data-strength-proof="NV.IND.MANF.ZS"]').click()
        expect(page.locator("dialog")).to_contain_text("26.248")
        expect(page.locator("dialog")).to_contain_text("WDI")
        page.locator("dialog form button").click()
        page.locator('.domain-cards a[href="#domain-2"]').click()
        expect(page.locator("#domain-2")).to_be_in_viewport()
        assert page.url.endswith("#domain-2")
        trend = page.locator("#domain-2 .domain-trend")
        trend.locator('[name="start"]').select_option("2021")
        trend.locator('[name="end"]').select_option("2022")
        trend.locator('[name="peer"]').select_option("USA")
        for key in ("NV.IND.MANF.CD", "NV.IND.MANF.KD.ZG", "NV.IND.MANF.ZS"):
            trend.locator('[name="measure"]').select_option(key)
            expect(trend.locator("svg g")).to_have_count(2)
        expect(trend.locator(".history-output")).to_contain_text("起止变化")
        trend.locator(".history-data>summary").click()
        expect(trend.locator("tbody tr")).to_have_count(2)
        trend.locator('[data-code="USA"][data-date="2021"]').click()
        expect(page.locator("dialog")).to_contain_text("美国")
        page.locator("dialog form button").click()
        page.goto(base + "?id=JPN")
        page.go_back()
        expect(trend.locator('[name="peer"]')).to_have_value("USA")
        expect(trend.locator('[name="measure"]')).to_have_value("NV.IND.MANF.ZS")
        expect(page.locator("#domain-2")).to_be_in_viewport()
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
        page.goto(base + "?id=MEX&y=2021")
        expect(page.locator(".findings")).to_contain_text("相对弱项")
        page.goto(base + "?id=KOR")
        expect(page.locator(".findings>details")).to_have_count(3)
        page.goto(base + "?id=ATA#domain-2")
        expect(page.locator("#domain-2")).to_be_in_viewport()
        expect(page.locator("#domain-2")).to_contain_text("暂无可用观测")
        assert not errors, errors
        browser.close()
    print("Profile evidence withdrawal, offline sources, overview, chapters and gaps passed.")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
