"""Read-only audit of joint.csv against a local site's raw series and exclusions."""
import argparse
import csv
import hashlib
import io
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

FIELDS = "代码 国家 指标代码 指标 年份 单位 数值 状态 排除原因 状态与脚注 来源 来源SHA256 共同样本".split()
NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(site):
    def read(name):
        text = (site / name).read_text(encoding="utf-8-sig")
        return json.loads(text.split("=", 1)[1].strip().removesuffix(";"))

    world = read("nations.js")
    strength = read("strength-data.js")
    for item in strength["extra"]:
        key = item["id"]
        require(key not in world["metrics"], f"重复扩展指标 {key}")
        world["metrics"][key] = item
        for entity, year, value, note in item["values"]:
            series = world["obs"].setdefault(entity, {}).setdefault(key, {})
            require(str(year) not in series, f"重复扩展观测 {entity}/{key}/{year}")
            series[str(year)] = value
            world["flags"].setdefault(entity, {}).setdefault(key, {})[str(year)] = note
    return world, strength["metrics"]


def expected(data, ids, metrics, year):
    world, catalog = data
    require(ids and len(set(ids)) == len(ids) and set(ids) <= world["ent"].keys(), "实体无效或重复")
    require(2 <= len(metrics) <= 5 and len(set(metrics)) == len(metrics)
            and set(metrics) <= catalog.keys(), "需要 2 至 5 个不同的比较指标")
    require(re.fullmatch("[0-9]{4}", year), "需要四位年份")
    rows = []
    for entity in ids:
        block = []
        for key in metrics:
            m = catalog[key]
            source = world["metrics"][key]
            require(source["unit"] == m["unit"], f"{key} 原始单位与比较单位不符")
            require(source["url"] and re.fullmatch("[0-9a-f]{64}", source["sha"]), f"{key} 来源无效")
            raw = world["obs"].get(entity, {}).get(key, {}).get(year)
            note = world["flags"].get(entity, {}).get(key, {}).get(year) or ""
            reason = m["excluded"].get(entity, {}).get(year, "")
            present = type(raw) in (int, float) and math.isfinite(raw)
            require(not reason or present, f"{entity}/{key}/{year} 缺测不能按口径排除")
            if not present:
                status = "缺测" if int(year) in m["years"] else "该年无值"
                note = m.get("missingNotes", {}).get(entity, {}).get(year, {}).get("note", "")
            elif reason:
                status = "按口径排除"
            else:
                status = "有值（零值）" if raw == 0 else "有值"
            value = raw if present and not reason else ""
            block.append(dict(zip(FIELDS[:-1], (
                entity, world["ent"][entity][0], key, m["label"], year, m["unit"],
                value, status, reason, note, source["url"], source["sha"],
            ), strict=True)))
        common = all(row["数值"] != "" for row in block)
        for row in block:
            row["共同样本"] = "是" if common else "否"
        rows.extend(block)
    return rows


def export_text(value):
    # saveCsv guards spreadsheet formulas only for string cells.
    if isinstance(value, str) and re.match(r"^\s*[=+@-]", value):
        return "'" + value
    return str(value)


def verify(payload, rows):
    reader = csv.reader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
    header = next(reader, [])
    require(len(header) == len(set(header)), "重复列名")
    require(set(FIELDS) <= set(header), f"缺列 {sorted(set(FIELDS) - set(header))}")
    actual = list(reader)
    require(len(actual) == len(rows), f"行数应为 {len(rows)}，实际 {len(actual)}")
    for index, (cells, row) in enumerate(zip(actual, rows), 2):
        require(len(cells) == len(header), f"第 {index} 行列数错误")
        record = dict(zip(header, cells))
        for field, value in row.items():
            cell = record[field]
            if field == "数值" and value != "":
                valid = (NUMBER.fullmatch(cell) and float(cell) == float(value)
                         and (value != 0 or not re.search("[1-9]", re.split("[Ee]", cell)[0])))
            else:
                valid = cell == export_text(value)
            require(valid, f"第 {index} 行 {row['代码']}/{row['指标代码']} {field} "
                    f"预期 {value!r}，实际 {cell!r}")
    return {"rows": len(rows), "statuses": dict(Counter(r["状态"] for r in rows)),
            "common": list(dict.fromkeys(r["代码"] for r in rows if r["共同样本"] == "是")),
            "csv_sha256": hashlib.sha256(payload).hexdigest()}


def self_test(data):
    gdp, internet, research = "NY.GDP.MKTP.CD", "IT.NET.USER.ZS", "GB.XPD.RSDV.GD.ZS"
    cases = [
        (["CAN", "USA"], [gdp, internet, research], "2023", ["CAN", "USA"], {"有值": 6}),
        (["IND", "CAN", "SOM"], [gdp, "EG.ELC.ACCS.ZS", research], "2023", ["CAN"],
         {"有值": 6, "缺测": 2, "按口径排除": 1}),
        (["SWE"], [gdp, "EIA.OIL.PROD"], "2025", ["SWE"], {"有值": 1, "有值（零值）": 1}),
        (["USA"], [gdp, internet, research, "EG.ELC.ACCS.ZS", "SM.POP.TOTL"], "2023", [],
         {"有值": 4, "该年无值": 1}),
        (["SOM"], [internet, gdp], "2022", ["SOM"], {"有值": 2}),
    ]

    def encode(matrix):
        out = io.StringIO(newline="")
        csv.writer(out, quoting=csv.QUOTE_ALL).writerows(matrix)
        return out.getvalue().encode("utf-8-sig")

    fixtures = []
    for ids, metrics, year, common, statuses in cases:
        rows = expected(data, ids, metrics, year)
        matrix = [FIELDS] + [[export_text(row[k]) for k in FIELDS] for row in rows]
        result = verify(encode(matrix), rows)
        require(result["common"] == common and result["statuses"] == statuses,
                f"样本基准变化 {ids} {result}")
        fixtures.append((rows, matrix))

    rejected = []

    def reject(name, rows, matrix):
        try:
            verify(encode(matrix), rows)
        except ValueError:
            rejected.append(name)
            return
        raise AssertionError(f"误接受 {name}")

    rows, matrix = fixtures[1]
    reject("漏缺测行", rows, matrix[:-1])
    reject("重复行", rows, matrix[:-1] + [matrix[1]])
    reject("实体顺序", rows, matrix[:1] + matrix[4:7] + matrix[1:4] + matrix[7:])
    reject("指标顺序", rows, matrix[:1] + [matrix[2], matrix[1]] + matrix[3:])
    reject("重复列", rows, [line + [line[0]] for line in matrix])
    reject("漏列", rows, [line[:-1] for line in matrix])
    for case, line, field, wrong in [
        (0, 1, "单位", "%"), (0, 1, "年份", "2022"), (0, 1, "数值", "2196593836347.42"),
        (0, 1, "来源", ""), (0, 1, "来源SHA256", "0" * 64),
        (1, 2, "排除原因", ""), (1, 2, "数值", "99.5"), (1, 2, "状态与脚注", ""),
        (1, 3, "数值", "0"), (1, 1, "共同样本", "是"), (2, 2, "数值", ""),
        (2, 2, "数值", "NaN"), (2, 2, "状态与脚注", ""), (3, 5, "状态", "缺测"),
        (4, 1, "状态", "按口径排除"),
    ]:
        rows, matrix = fixtures[case]
        changed = [r.copy() for r in matrix]
        changed[line][FIELDS.index(field)] = wrong
        reject(f"{case}/{line}/{field}={wrong}", rows, changed)
    return {"mode": "synthetic_csv", "cases": len(cases), "rejected": rejected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--csv", type=Path)
    mode.add_argument("--self-test", action="store_true")
    for key in ("ids", "metrics", "year"):
        parser.add_argument("--" + key)
    args = parser.parse_args()
    if args.csv and not all((args.ids, args.metrics, args.year)):
        parser.error("--csv requires --ids --metrics --year")
    data = load(args.site)
    if args.self_test:
        result = self_test(data)
    else:
        ids, metrics = args.ids.split(","), args.metrics.split(",")
        result = verify(args.csv.read_bytes(), expected(data, ids, metrics, args.year))
        result.update(ids=ids, metrics=metrics, year=args.year)
    print(json.dumps({"passed": True, **result}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, csv.Error, AssertionError) as error:
        print(json.dumps({"passed": False, "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
