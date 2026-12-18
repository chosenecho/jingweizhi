"""Independent census of the phase 9 atlas. Run at repository root with Python 3.12."""
import argparse
import csv
import hashlib
import io
import json
import math
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

YEARS = tuple(map(str, range(2021, 2026)))


def parse(path):
    return json.loads(path.read_text("utf-8-sig").split("=", 1)[1].strip().removesuffix(";"))


def expect(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_wdi(meta, obs, ids):
    path = Path("evidence/sources/validation-wdi.zip")
    keys = {k for k, m in meta.items() if m["source"] == "WDI"}
    expect({meta[k]["sha"] for k in keys} == {digest(path)}, "WDI hash")
    found = {}
    with zipfile.ZipFile(path) as z, z.open("WDICSV.csv") as f:
        reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))
        headers = next(reader)
        columns = [(headers.index(y), y) for y in YEARS]
        for r in reader:
            if not r or r[1] not in ids or r[3] not in keys:
                continue
            for j, year in columns:
                if r[j]:
                    found[r[1], r[3], year] = float(r[j])
    diffs = []
    for iso in sorted(ids):
        for k in sorted(keys):
            for y in YEARS:
                a = obs.get(iso, {}).get(k, {}).get(y)
                b = found.get((iso, k, y))
                if a != b:
                    diffs.append((iso, k, y, a, b))
    return dict(metrics=len(keys), cells=len(ids)*len(keys)*5, observed=len(found), differences=len(diffs)), diffs


def audit(base, wdi):
    site = base / "site"
    manifest = dict(reversed(line.split("  ", 1)) for line in (site/"SHA256SUMS.txt").read_text().splitlines())
    for name in ("nations.js", "strength-data.js"):
        expect(manifest[name] == digest(site/name), name)
    world = parse(site/"nations.js")
    data = parse(site/"strength-data.js")
    trial = parse(base/"data.js")
    ids, ms = set(data["countries"]), data["metrics"]
    domains = data["domains"]
    mapped = set(trial["mapKeys"])
    expect((len(ids), len(ms), len(mapped), len(world["ent"])) == (194, 206, 42, 249), "baseline")
    expect(ids == set(trial["names"]) and mapped <= set(ms), "membership")
    expect(digest(site/"SHA256SUMS.txt") == trial["manifest"], "manifest")
    meta, obs, notes = world["metrics"], world["obs"], world["flags"]
    for ext in data["extra"]:
        key = ext["id"]
        expect(key not in meta, key)
        meta[key] = ext
        for iso, year, value, note in ext["values"]:
            points = obs.setdefault(iso, {}).setdefault(key, {})
            expect(str(year) not in points, (iso,key,year))
            points[str(year)] = value
            notes.setdefault(iso, {}).setdefault(key, {})[str(year)] = note
    outputs = {}
    def table(name, header, rows):
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header.split("|"))
        writer.writerows(rows)
        outputs[name + ".csv"] = stream.getvalue().encode("utf-8-sig")
    groups = defaultdict(Counter)
    countries = defaultdict(Counter)
    detail, yearly, spare, exceptions, priority = [], [], [], [], []
    rank_rows = 0
    ignore = re.compile(r"\b(?:Integrated Household Budget Survey|Bureau of Budget and Planning)\b", re.I | re.ASCII)
    reject = re.compile(r"forecast|projection|budget|预测|预算|计划值", re.I)
    for k, m in sorted(meta.items()):
        formal = k in ms
        f = ms.get(k, {})
        label = f.get("label", m["label"])
        domain = domains[f["domain"]] if formal else "未归入八领域"
        suites = ["正式"] + (["地图"] if k in mapped else [])
        source = m["source"]
        annual = defaultdict(Counter)
        good = defaultdict(dict)
        for iso in sorted(ids):
            raw = obs.get(iso, {}).get(k, {})
            state = []
            for y in YEARS:
                v = raw.get(y)
                note = notes.get(iso, {}).get(k, {}).get(y, "") or ""
                reason = f.get("excluded", {}).get(iso, {}).get(y)
                if v is None:
                    status = "整年未收录" if formal and int(y) not in f["years"] else "缺测"
                    extra = f.get("missingNotes", {}).get(iso, {}).get(y)
                    if extra:
                        exceptions.append((iso, k, y, "", status, extra["reading"], extra["note"]))
                else:
                    expect(math.isfinite(v), (iso,k,y))
                    out = bool(reject.search(ignore.sub("", note)))
                    if formal:
                        expect(out == bool(reason), (iso,k,y,note))
                    if out:
                        status = "排除"
                        exceptions.append((iso,k,y,v,status,reason or "未纳入候选按同规则初筛",note))
                    else:
                        status = "零值" if v == 0 else "有值"
                        good[y][iso] = v
                        annual[y]["可用"] += 1
                state.append(status)
                annual[y][status] += 1
                if not formal:
                    continue
                countries[iso, domain][y] += iso in good[y]
                for suite in suites:
                    c = groups[suite, domain]
                    c[status] += 1
                    c[y] += iso in good[y]
            if not formal:
                continue
            last = next((y for y in YEARS[::-1] if iso in good[y]), "")
            newest = f["latest"].get(iso)
            expect((not last and not newest) or (last and newest and
                   str(newest["year"]) == last and newest["value"] == good[last][iso]), (iso,k,last))
            freshness = "全期无值" if not last else "止于2023或更早" if last < "2024" else "有近期值"
            countries[iso,domain][freshness] += 1
            for suite in suites:
                groups[suite,domain][freshness] += 1
            detail.append((iso,world["ent"][iso][0],domain,k,label,"是" if k in mapped else "否",*state,last,freshness))
        if not formal:
            spare.append((k,label,m["unit"],source,*(len(good[y]) for y in YEARS),m["sha"]))
            continue
        for suite in suites:
            groups[suite,domain]["metrics"] += 1
        for y in YEARS:
            ranked = f["rankings"].get(y, [])
            expect(len(ranked)==len(good[y]) and {r["id"]:r["value"] for r in ranked}==good[y], (k,y))
            rank_rows += len(ranked)
            if k in mapped:
                expect(trial["metrics"][k]["years"].get(y, []) == ranked, (k,y,"map"))
            a = annual[y]
            prev = good[str(int(y)-1)]
            yearly.append((domain,k,label,m["unit"],source,"是" if k in mapped else "否",y,a["可用"],a["零值"],
                           a["缺测"],a["排除"],a["整年未收录"],len(good[y].keys()-prev.keys()) if y!="2021" else "",
                           len(prev.keys()-good[y].keys()) if y!="2021" else "",m["sha"]))
        priority.append((domain,k,label,source,"是" if k in mapped else "否",*(len(good[y]) for y in YEARS),
                         len(set.intersection(*(set(good[y]) for y in YEARS))),m["sha"]))
    table("country-metric","代码|国家|领域|指标代码|指标|地图|2021|2022|2023|2024|2025|最近可用年|时效",detail)
    table("annual","领域|指标代码|指标|单位|来源|地图|年份|可用含零|其中零值|缺测|排除|整年未收录|较上年进入|较上年退出|来源摘要",yearly)
    table("exceptions","国家|指标|年|原值|状态|原因|原表脚注",exceptions)
    table("indicators","领域|指标代码|指标|来源|地图|2021|2022|2023|2024|2025|五年连续|来源摘要",priority)
    table("countries","代码|国家|领域|指标总数|2021|2022|2023|2024|2025|全期无值|止于2023或更早",
          ((iso,world["ent"][iso][0],d,groups["正式",d]["metrics"],*(c[y] for y in YEARS),c["全期无值"],c["止于2023或更早"])
           for (iso,d),c in sorted(countries.items())))
    table("nonranking","代码|名称|说明",((iso,world["ent"][iso][0],"不进入194国排名分母") for iso in sorted(set(world["ent"])-ids)))
    table("reserve","代码|标签|单位|来源|2021|2022|2023|2024|2025|来源摘要",sorted(spare,key=lambda r:-r[7]))
    table("unresolved","领域|原候选名",((a["domain"],a["label"]) for a in data["audit"] if a["decision"]=="待补充"))
    totals = {}
    coverage = []
    for suite in ["正式","地图"]:
        total = sum((groups[suite,d] for d in domains), Counter())
        totals[suite] = dict(total)
        for d in [*domains,"合计"]:
            c = total if d=="合计" else groups[suite,d]
            eligible = sum(c[y] for y in YEARS)
            cells = c["metrics"]*194*5
            expect(cells==eligible+c["排除"]+c["整年未收录"]+c["缺测"], (suite,d))
            coverage.append((suite,d,c["metrics"],*(c[y] for y in YEARS),cells,eligible,c["零值"],c["排除"],c["缺测"],c["整年未收录"],c["全期无值"],c["止于2023或更早"]))
    table("coverage","范围|领域|指标数|2021|2022|2023|2024|2025|五年位置|五年可用|其中零值|排除|缺测|整年未收录|全期无值国家指标对|止于2023或更早国家指标对",coverage)
    summary=dict(manifest=trial["manifest"], map_sha=digest(base/"data.js"), scope=data["scope"],
                 totals=totals, ranked=rank_rows,reserve=len(spare),reserve100=sum(r[7]>=100 for r in spare),
                 annual_offmap_2024=totals["正式"]["2024"]-totals["地图"]["2024"])
    if wdi:
        summary["wdi"], diffs=check_wdi(meta,obs,ids)
        table("wdi-differences","国家|指标|年份|站内|原件",diffs)
    outputs["summary.json"]=(json.dumps(summary,ensure_ascii=False,indent=2)+"\n").encode()
    return outputs, summary


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--base",type=Path,default=Path("work/phase9-world"))
    parser.add_argument("--out",type=Path,default=Path("work/phase10-audit"))
    parser.add_argument("--verify",action="store_true")
    parser.add_argument("--wdi",action="store_true")
    args=parser.parse_args()
    reports, summary=audit(args.base,args.wdi)
    if not args.verify:
        args.out.mkdir(parents=True,exist_ok=False)
    for name,raw in reports.items():
        if args.verify:
            expect((args.out/name).read_bytes()==raw,name)
        else:
            (args.out/name).write_bytes(raw)
    print(json.dumps(summary,ensure_ascii=False))
