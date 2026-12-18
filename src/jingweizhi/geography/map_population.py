"""Reproduce the offline population grid from the WorldPop 2025 country release.

Only this explicit import needs the original GeoTIFFs. Integration reads the
locked sparse grid. Each national pixel contributes once, including borders.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import rasterio

from ..common.paths import ROOT

CURATED = ROOT / "data/curated/map-population.json"
CATALOG = "https://hub.worldpop.org/rest/data/pop/G2_CN_POP_R25A_1km"
BASE = "https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/"
DOI = "https://doi.org/10.5258/SOTON/WP00840"
LICENSE = ("WorldPop, University of Southampton · Bondarenko 等 (2025) · "
           "CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ · "
           "含 Microsoft Building Footprints 等上游，衍生数据库按 ODbL 1.0 "
           "https://opendatacommons.org/licenses/odbl/1-0/ 共享")
EXCLUDED = {"CHN", "HKG", "MAC", "TWN"}
FACTOR = 30
SHAPE = 576, 1440
STEP = 0.0083333333


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def catalog_records(path):
    rows = [r for r in json.loads(path.read_bytes())["data"] if r["popyear"] == "2025"]
    records = {("XKX" if r["iso3"] == "KOS" else r["iso3"]): r["id"] for r in rows}
    if (len(rows) != 242 or len(records) != 242 or not EXCLUDED <= records.keys()
            or len(set(records.values())) != 242
            or not all(k.isascii() and k.isalpha() and k.isupper() and len(k) == 3
                       for k in records)):
        raise ValueError("unexpected WorldPop R2025A catalog")
    return {k: records[k] for k in sorted(records.keys() - EXCLUDED)}


def add_country(path, totals, counts):
    """Group on global cell boundaries, even when the source origin is offset."""
    valid_count = 0
    sums = []
    with rasterio.open(path) as ds:
        t = ds.transform
        x, y = (t.c + 180) / STEP, (84 - t.f) / STEP
        left, top = round(x), round(y)
        if (not ds.crs or ds.crs.to_epsg() != 4326 or ds.count != 1
                or ds.nodata != -99999 or t.b or t.d or abs(t.a-STEP) > 1e-10
                or abs(t.e+STEP) > 1e-10 or max(abs(left-x), abs(top-y)) > .001
                or min(left, top) < 0 or top + ds.height > SHAPE[0]*FACTOR
                or left + ds.width > SHAPE[1]*FACTOR):
            raise ValueError(f"unexpected grid {path.name}")
        for _, window in ds.block_windows(1):
            a = ds.read(1, window=window)
            rows, cols = np.nonzero(a != ds.nodata)
            values = a[rows, cols].astype(np.float64)
            if not np.isfinite(values).all() or (values < 0).any():
                raise ValueError(f"invalid population {path.name}")
            idx = ((rows + top + int(window.row_off)) // FACTOR,
                   (cols + left + int(window.col_off)) // FACTOR)
            np.add.at(totals, idx, values)
            np.add.at(counts, idx, 1)
            valid_count += values.size
            sums.append(float(values.sum()))
    if not valid_count:
        raise ValueError(f"no valid source pixels {path.name}")
    return dict(sha256=sha(path), bytes=path.stat().st_size, valid=valid_count,
                persons=math.fsum(sums))


def extract(catalog, folder):
    totals = np.zeros(SHAPE, dtype=np.float64)
    counts = np.zeros(SHAPE, dtype=np.int32)
    sources = {}
    japan = []
    for code, record in catalog_records(catalog).items():
        path = folder / f"{code}.tif"
        url = f"{BASE}{code}/v1/1km_ua/constrained/{code.lower()}_pop_2025_CN_1km_R2025A_UA_v1.tif"
        if code == "JPN":
            national, valid = np.zeros_like(totals), np.zeros_like(counts)
            summary = add_country(path, national, valid)
            japan = [[int(i), float(national.flat[i]), int(valid.flat[i])]
                     for i in np.flatnonzero(valid)]
            totals += national
            counts += valid
        else:
            summary = add_country(path, totals, counts)
        sources[code] = dict(record=record, url=url, **summary)
    cells = [[int(i), float(totals.flat[i]), int(counts.flat[i])]
             for i in np.flatnonzero(counts)]
    result = dict(version=1, catalog=CATALOG, catalog_sha256=sha(catalog),
                  doi=DOI, license=LICENSE, retrieved="2026-12-14", year=2025,
                  excluded=sorted(EXCLUDED), sources=sources,
                  bounds=[-180, -60, 180, 84], resolution=.25,
                  quantity="population_per_cell", cells=cells, japan=japan)
    validate(result)
    return result


def validate(data):
    sources = data["sources"]
    if (data["version"] != 1 or data["year"] != 2025 or data["doi"] != DOI
            or data["quantity"] != "population_per_cell" or data["resolution"] != .25
            or data["bounds"] != [-180, -60, 180, 84] or data["license"] != LICENSE
            or data["excluded"] != sorted(EXCLUDED) or EXCLUDED.intersection(sources)
            or len(sources) != 238 or len({s["record"] for s in sources.values()}) != 238):
        raise ValueError("invalid population source or scope")
    last = -1
    for index, value, count in data["cells"]:
        if (type(index) is not int or not last < index < math.prod(SHAPE)
                or not math.isfinite(value) or value < 0 or type(count) is not int or count <= 0):
            raise ValueError("invalid population cell")
        last = index
    if (not math.isclose(math.fsum(c[1] for c in data["japan"]), sources["JPN"]["persons"])
            or sum(c[2] for c in data["japan"]) != sources["JPN"]["valid"]):
        raise ValueError("Japan population balance mismatch")
    expected = math.fsum(s["persons"] for s in sources.values())
    actual = math.fsum(c[1] for c in data["cells"])
    if (not math.isclose(expected, actual, rel_tol=1e-13, abs_tol=1e-5)
            or sum(s["valid"] for s in sources.values()) != sum(c[2] for c in data["cells"])):
        raise ValueError("population balance mismatch")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = extract(args.catalog, args.folder)
    with args.output.open("x", encoding="utf8") as out:
        json.dump(result, out, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
