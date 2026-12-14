"""Extract only the named facts in tables.csv. No analytics or network at build time."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
SOURCE = "https://www.index.go.kr/unity/potal/"
YEAR = "自然年"
END = "年末"


def schema():
    with (ROOT / "tables.csv").open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f, delimiter="|")


def code6(code):
    return code + "01" if len(code) == 4 else code


def url(code):
    return (SOURCE + "eNara/sub/showStblGams3.do?freq=Y&idx_cd="
            + code[:4] + "&period=N&stts_cd=" + code6(code))


def meta_url(code):
    return SOURCE + "main/EachDtlPageDetail.do?idx_cd=" + code[:4]


def compact(tag):
    return " ".join(" ".join(tag.stripped_strings).split())


def parse(code, data):
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(data.decode("utf-8"), "html.parser")
    table = soup.select_one("#t_Table_" + code6(code))
    if table is None:
        raise ValueError(f"Missing public table {code}")
    title = compact(soup).split("출처영역해제")[-1].split("[단위")[0].strip()
    if not 1 <= len(title) < 110:
        raise ValueError(f"Unexpected heading for {code}")
    hdr = [[compact(c) for c in tr.select("th,td")] for tr in table.select("thead tr")]
    cols = hdr[0][1:]
    is_power = code == "1339"
    if not is_power and not all(re.fullmatch(r"20\d\d|19\d\d", y) for y in cols):
        raise ValueError((code, cols))
    keep = {}
    output = {}

    def put(label, year, value):
        if not "2021" <= year <= ("2026" if code in ("1686", "1699") else "2025"):
            return
        values = output.setdefault(label, {})
        if year in values:
            raise ValueError(f"Ambiguous row {code}, {label}, {year}")
        values[year] = value

    for i, tr in enumerate(table.select("tbody tr")):
        # Expand the row headers. '소계' can appear under different parents.
        keep = {j: pair for j, pair in keep.items() if pair[1] > i}
        for th in tr.select("th"):
            j = len(keep)
            keep[j] = (compact(th), i + int(th.get("rowspan", 1)))
        labels = [x[0] for x in keep.values()]
        vals = [compact(t) for t in tr.select("td")]
        if not vals:
            continue
        label = " / ".join(labels)
        if is_power:
            for col, val in zip(cols, vals, strict=True):
                put(labels[-1] + " / " + col, labels[0], val)
            continue
        width = {"1206": 2, "1686": 3, "2455": 2, "245502": 2}.get(code, 1)
        if len(cols) * width != len(vals):
            raise ValueError(f"Column count changed, {code} {label}")
        for j, year in enumerate(cols):
            block = vals[j*width:(j+1)*width]
            if code in ("2455", "245502"):
                if label.endswith("위"):
                    put(block[0], year, block[1])
            elif width > 1:
                for k, val in enumerate(block):
                    put(label + " / " + hdr[1][j*width+k], year, val)
            else:
                put(label, year, block[0])
    return title, output


def number(value):
    value = value.replace(",", "")
    return float(value) if "." in value else int(value)


def load_page(path, link, online):
    if not path.exists() and online:
        import requests
        r = requests.get(link, timeout=35)
        r.raise_for_status()
        if "국가지표체계" not in r.content.decode("utf-8") and "나라지표" not in r.content.decode("utf-8"):
            raise ValueError(f"Unexpected page at {link}")
        path.write_bytes(r.content)
        time.sleep(.5)
    return path.read_bytes()


def extract(directory, online=False):
    from bs4 import BeautifulSoup
    candidate = {}
    for spec in schema():
        code, row = spec["code"], spec["row"]
        if code in candidate and code != next(reversed(candidate)):
            raise ValueError(f"Rows must be grouped by table: {code}")
        if code not in candidate:
            data = load_page(directory / (code + ".html"), url(code), online)
            page = load_page(directory / (code[:4] + "m.html"), meta_url(code), online)
            stamp = re.search(r"최근 갱신일\s*:\s*(\d{4}-\d{2}-\d{2})",
                              compact(BeautifulSoup(page.decode("utf-8"), "html.parser")))
            if not stamp:
                raise ValueError(f"No revision date for {code}")
            title, rows = parse(code, data)
            candidate[code] = dict(title=title, updated=stamp[1],
                                   sha256=hashlib.sha256(data).hexdigest(), facts={})
        if row not in rows:
            raise ValueError((code, row, list(rows)))
        # Do not publish the truncated amount from 125601. See the white paper.
        values = {k: number(v) for k, v in sorted(rows[row].items())
                  if v not in ("-", "") and (code, row, k) != ("1256", "국내선 화물량", "2023")}
        if not values or row in candidate[code]["facts"]:
            raise ValueError((code, row))
        candidate[code]["facts"][row] = values
    return candidate


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a local e-Nara comparison file.")
    parser.add_argument("--fetch", action="store_true",
                        help="Download missing pages to cache/candidate without touching the published data.")
    args = parser.parse_args()
    directory = CACHE / "candidate" if args.fetch else CACHE
    directory.mkdir(parents=True, exist_ok=True)
    fresh = extract(directory, args.fetch)
    path = directory / "enara.json"
    path.write_text(json.dumps(fresh, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(len(fresh), "tables,", sum(len(v["facts"]) for v in fresh.values()), "series,", path)
    frozen = ROOT / "enara.json"
    if frozen.exists():
        baseline = json.loads(frozen.read_text(encoding="utf-8"))
        for code, table in fresh.items():
            diff = [k for k in table if table[k] != baseline.get(code, {}).get(k)]
            if diff:
                print(code, ", ".join(diff))
