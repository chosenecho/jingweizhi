"""Offline country-pair, regional ranking, map and CSV acceptance."""
import csv
import os
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright


def export(page, selector):
    with page.expect_download() as capture:
        page.click(selector)
    with capture.value.path().open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main(site):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("MAP_BROWSER_EXECUTABLE") or None)
        page = browser.new_page(offline=True)
        page.set_default_timeout(6000)
        errors = []
        page.on("pageerror", lambda e: (errors.append(str(e)), print(e)))
        page.goto((site/"compare.html").as_uri()+"?pair=JPN,USA")
        expect(page.locator("#pairResults article")).to_have_count(8)
        data = export(page, "#pairExport")
        assert len(data) == page.locator("#pairResults tbody tr").count()
        common = page.evaluate("""() => Object.fromEntries(Object.keys(strength.metrics).map(k=>
            [k,Math.max(0,...years.filter(y=>["JPN","USA"].every(i=>strengthPoint(i,k,y))))]))""")
        assert all(int(r["年份"] or 0) == common[r["指标代码"]] for r in data)
        assert any(not r["年份"] and r["左可用年份"] and r["右可用年份"] for r in data)
        assert any(r["差距单位"] == "个百分点" and r["差距（左减右）"] for r in data)
        population = next(r for r in data if r["指标代码"] == "SP.POP.TOTL")
        assert population["机构"] and population["原文"]
        page.click("#pairSwap")
        assert page.input_value("#pairLeft") == "USA"
        page.select_option("#pairYear", "2021")
        page.reload()
        assert page.input_value("#pairLeft") == "USA"
        assert page.input_value("#pairYear") == "2021"
        page.evaluate("obs.JPN['SP.POP.TOTL'][2021]=0")
        page.select_option("#pairRight", "KOR")
        page.select_option("#pairRight", "JPN")
        data = export(page, "#pairExport")
        assert all(r["年份"] == "2021" for r in data)
        assert any(not r["左值"] and not r["差距（左减右）"] for r in data)
        population = next(r for r in data if r["指标代码"] == "SP.POP.TOTL")
        assert population["右值"] == "0" and population["倍数（左除以右）"] == ""
        assert float(population["差距（左减右）"]) == float(population["左值"])
        page.goto((site/"world.html").as_uri()+"?id=JPN&m=SP.POP.TOTL&y=2023")
        page.select_option("#mapArea", "region")
        expect(page.locator("#mapRanking [aria-current]")).to_contain_text("日本")
        codes = page.evaluate("Array.from(rankPoints.keys())")
        assert "JPN" in codes and "USA" not in codes and len(codes)>2
        assert page.evaluate("mapPoint('USA')===undefined")
        page.click("#mapFullRanking")
        expect(page.locator("#rankArea")).to_have_value("region")
        expect(page.locator("#rankTable [aria-current]")).to_contain_text("日本")
        assert page.locator("#rankNeighbors [data-read]").count() == 5
        ranked = [r for r in export(page, "#rankExport") if r["排名"]]
        assert [r["代码"] for r in ranked] == codes
        assert all(int(r["有效国家样本"]) == len(codes) and r["观测年份"] == "2023" for r in ranked)
        page.select_option("#rankArea", "world")
        assert page.locator("#rankTable tbody tr").count() > len(codes)
        page.locator('#rankTable a[href^="compare.html"]').first.click()
        expect(page.locator("#pairLeft")).to_have_value("JPN")
        expect(page.locator("#pairYear")).to_have_value("2023")
        page.goto((site/"rankings.html").as_uri()+"?m=NY.GDP.MKTP.CD&y=2025")
        model_ids = page.evaluate("""strength.metrics['NY.GDP.MKTP.CD'].rankings[2025]
            .filter(r=>/statistical_model_estimate|自建|面板趋势模型/i.test(r.flag)).map(r=>r.id)""")
        assert model_ids
        report = export(page, "#rankExport")
        omitted = [r for r in report if r["代码"] in model_ids]
        assert len(omitted) == len(model_ids)
        assert all(not r["排名"] and not r["数值"] and "自建" in r["排除原因"] for r in omitted)
        page.locator("#rankExcluded [data-model-id]").first.click()
        expect(page.locator("dialog")).to_contain_text("自建")
        assert not errors, errors
        print("Offline pair, map, ranking and CSV passed", len(data), len(codes))
        browser.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
