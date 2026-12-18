"""Rebuild from local original files with --write. Default verification is read only."""
import argparse
import csv
import hashlib
import io
import json
import zipfile
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "work" / "p11-mfg"
INDEX = "https://www.esri.cao.go.jp/jp/sna/sonota/seisanqna/seisanqna_2026q2.html"
BASE = "https://www.esri.cao.go.jp/jp/sna/data/data_list/seisanqna/files/tables/b2020/2026q2/"
SHA = {
    "jp-qna.html": "696e19318c14f089ba0fbf583a9bfa4275f29e126adc2790298eb2e71d2a653e",
    "gaku-mgf.csv": "89cfc9d3dbc89649617c9b503a301441bb64a1cf8dd9b505be0fce12b83257aa",
    "gaku-jgf.csv": "ca1d15757e377970473e3a43c037a4eb4bf285ba25e5a9658c5ee0f0b42a9e01",
    "36100487.zip": "ac23bf080799b60dbc46de0f8d4fb2f7bc5fef244daa4c1e9b032dcc11e86010",
    "36100710.zip": "1fbe42bb01f56513764bb1d25dd3930546aec20d9097619f8840318d48d2005c",
    "36100711.zip": "76bbafbd8dd5ab3297dfa7e90f7185d9dde29b9a9d0b3da8e3e262082e1117d7",
}


def japan():
    index = (DATA / "jp-qna.html").read_text("utf8")
    assert INDEX in index and "年10月9日公表" in index
    series = {}
    for kind, title, units in [
        ("mgf", "Nominal", "(Billions Yen)"),
        ("jgf", "Real", "(Billions of Chained (2020) Yen)"),
    ]:
        assert f"gaku-{kind}26q2.csv" in index
        with (DATA / f"gaku-{kind}.csv").open(encoding="cp932", newline="") as f:
            rows = list(csv.reader(f))
        assert rows[5][2] == title + ", Original Series" and rows[5][-1] == units
        assert rows[7][5] == "3. Manufacturing"
        assert rows[7][36] == "Gross domestic product (Expenditure Approach)"
        for year in (2024, 2025):
            quarters = [r for r in rows if r and r[0] == str(year)]
            assert [r[2] for r in quarters] == [f"{year}Q{i}" for i in range(1, 5)]
            for col in (5, 36):
                series[kind, year, col] = sum(Decimal(r[col]) for r in quarters)
    nominal = series["mgf", 2025, 5]
    gdp = series["mgf", 2025, 36]
    real = series["jgf", 2025, 5]
    prior = series["jgf", 2024, 5]
    assert (nominal, gdp, real, prior) == tuple(map(Decimal, ("121800", "666440.8", "109902.3", "110990.4")))

    def indicator(code, base, label, unit, value, guide, kind="mgf"):
        return dict(
            id="ESRI.MANF." + code, base="NV.IND.MANF." + base,
            label=label + "（日本内阁府）", unit=unit, source="日本内阁府 ESRI",
            release="2026-10-09 · 2026 年第二季度生产法季度国民账户参考系列",
            url=BASE + f"gaku-{kind}26q2.csv", sha=SHA[f"gaku-{kind}.csv"],
            terms="日本内阁府《公共数据使用条款》第 1.0 版，注明来源与加工，保留第三方权利及例外。https://www.cao.go.jp/notice/rule.html",
            guide="据内阁府未季调季度原表按日历年合计，参考系列可能修订。" + guide,
            values=[["JPN", 2025, float(value), "2025Q1–Q4，本站按原表汇算"]],
        )
    return [
        indicator("JPY", "CD", "制造业增加值", "十亿当年日元", nominal,
                  "按当年日元计价，未折算为 WDI 使用的当年美元。"),
        indicator("ZS", "ZS", "制造业增加值占 GDP 比重", "%", nominal * 100 / gdp,
                  "现价制造业增加值除以同版支出法现价 GDP，与 WDI 的版本和核算口径可能不同。"),
        indicator("KD.ZG", "KD.ZG", "制造业增加值实际增长率", "%", (real / prior - 1) * 100,
                  "按 2020 年链式价格合计后与 2024 日历年相比，与 WDI 版本可能不同。", "jgf"),
    ]


def canada():
    audit = []
    for code in ("36100487", "36100710", "36100711"):
        industry = "Manufacturing [BS3A0]" if code == "36100487" else "Manufacturing [31-33]"
        provincial = code == "36100711"
        with zipfile.ZipFile(DATA / (code + ".zip")) as z, z.open(code + ".csv") as raw:
            rows = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            header = next(rows)
            relevant = [
                dict(zip(header, row)) for row in rows
                if (row[3] == "Current dollars" and row[4] == industry if provincial
                    else row[1] == "Canada" and row[3] == industry)
            ]
        current = [r for r in relevant if r["REF_DATE"] == "2025"]
        latest = max(r["REF_DATE"] for r in relevant if r["VALUE"])
        if provincial:
            assert len(current) == len({r["GEO"] for r in current}) == 13
            assert all(r["STATUS"] == ".." and not r["VALUE"] for r in current)
        else:
            assert not current and latest == "2023"
        audit.append(dict(
            url=f"https://www150.statcan.gc.ca/n1/tbl/csv/{code}-eng.zip",
            sha=SHA[code + ".zip"], industry=industry, last_nonempty_year=latest,
            scope="provinces and territories" if provincial else "Canada",
            rows_2025=current,
        ))
    return audit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    write = parser.parse_args().write
    for name, digest in SHA.items():
        assert hashlib.sha256((DATA / name).read_bytes()).hexdigest() == digest, name
    extra = japan()
    for name, obj in [("extra.json", extra), ("canada.json", canada())]:
        path = DATA / name
        if write:
            path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
        assert json.loads(path.read_text("utf8")) == obj, name
    print("JPN", {s["id"]: s["values"][0][2] for s in extra}, "CAN 2025 nominal unavailable in 3 tables")
