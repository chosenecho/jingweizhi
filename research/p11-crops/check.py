"""复验原表、人工转录清单和单位换算。默认离线只读，--create 生成交付物。"""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "work/p11-crops"
RAW = WORK / "raw"
TSV = Path(__file__).with_name("transcription.tsv")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build():
    trial = json.JSONDecoder().raw_decode(
        (ROOT / "work/phase10-world/data.js").read_text(encoding="utf8").split("=", 1)[1]
    )[0]
    assert len(trial["names"]) == 194
    data = TSV.read_bytes().replace(b"\r\n", b"\n")
    assert sha(data) == "4eb8894d886e4e744c326d2b5d8efb2ca551ebc27c4b2265a9c303c20bb4a4f0"
    manifest = []
    values = []
    for row in csv.DictReader(data.decode().splitlines(), delimiter="\t"):
        iso = row["iso"]
        assert iso in trial["names"]
        url = f"https://cb.apps.fao.org/country/{iso}/pdf/{iso}.pdf"
        assert (RAW / f"{iso}.pdf.url").read_text() == url
        pdf = RAW / f"{iso}.pdf"
        assert sha(pdf.read_bytes()) == row["pdf_sha256"]
        with pymupdf.open(pdf) as doc:
            header = " ".join(doc[0].get_text().split())
            date = re.search(r"Reference Date:\s*(\d+-[A-Za-z]+[- ]2026)", header)[1]
            page = doc[int(row["page"]) - 1]
            image = doc.extract_image(page.get_images()[int(row["index"])][0])
            assert sha(image["image"]) == row["table_sha256"]
        assert row["year_column"] in ("2025", "2025 estimate")
        assert row["rice"] in ("Rice (paddy)", "-")
        rice = "稻谷按未碾磨重量" if row["rice"] != "-" else "表内未单列稻谷"
        status = "估计" if row["year_column"].endswith("estimate") else "历史列"
        kt = int(row["total_kt"])
        assert kt > 0
        note = (f"{date} p.{row['page']} Cereal Production · {row['year_column']}（{status}）"
                f" Total {kt:,} 千吨，{rice}。{url}")
        manifest.append(dict(row, url=url, date=date))
        values.append([iso, 2025, kt * 1000, note])
    assert len(set(v[0] for v in values)) == len(values) == 17
    assert sum(row["year_column"] == "2025 estimate" for row in manifest) == 7
    index = json.dumps(manifest, ensure_ascii=False, indent=2).encode()
    extra = [dict(
        id="FAO.GIEWS.CEREALS", base="AG.PRD.CREL.MT", label="谷物总产量（FAO GIEWS）",
        unit="吨", source="FAO GIEWS", release="2026 年国别简报 · 2025 年产量",
        url="https://www.fao.org/giews/countrybrief/index.jsp", sha=sha(index),
        terms="© FAO。仅供本机核对，国别简报及表图不随站点对外分发。",
        guide="取各国简报谷物产量表的 2025 年合计，按原表千吨换算，精度仍为千吨。"
              "含 7 国估计值，排除预测和跨年贸易量。单列大米时按稻谷重量，未单列时不推断。"
              "作物范围与收获年度按各国简报，可能有别于世界银行序列。校验值对应原件清单。",
        values=values)]
    return {"sources.json": index, "extra.json": json.dumps(extra, ensure_ascii=False, indent=2).encode()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--create", action="store_true")
    args = parser.parse_args()
    for name, data in build().items():
        if args.create:
            (WORK / name).write_bytes(data)
        assert (WORK / name).read_bytes() == data
    print("GIEWS 2025 OK: 17 PDFs + 17 source tables, 10 historical, 7 estimates, 0 forecasts.")
