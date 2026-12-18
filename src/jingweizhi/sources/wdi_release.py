"""Validate the reviewed WDI extract and export an independent download."""
import csv
import json
import math
from pathlib import Path
from ..common.paths import ROOT
from ..indicators.build import COUNTRIES

INPUT = ROOT / "data/curated/pilot-wdi-gdp-consumption.json"
OUTPUT = "pilot-wdi-gdp-consumption.csv"
INDICATORS = {"NY.GDP.MKTP.KD": "constant 2015 US$", "NE.CON.PRVT.ZS": "% of GDP"}
FIELDS = ["iso3", "country", "indicator", "indicator_name", "year", "value", "unit", "missing_status", "source", "source_url", "license", "license_url", "source_sha256", "citation", "changes", "scope"]

def build(output, source=INPUT):
    data = json.loads(Path(source).read_text(encoding="utf-8-sig"))
    meta = data["source"]
    expected_hash = "abbe23673c4e33387e8a7bd02fe31ca26fff841377fa5ce855c18094b1ec52af"
    if data.get("schema_version") != 1 or meta.get("source_sha256") != expected_hash:
        raise ValueError("Invalid WDI version or source hash")
    if meta.get("license") != "CC BY 4.0" or meta.get("license_url") != "https://creativecommons.org/licenses/by/4.0/":
        raise ValueError("Invalid WDI license")
    if any(not meta.get(k) for k in ("source_url", "citation", "changes", "scope", "organization", "dataset")):
        raise ValueError("Incomplete WDI provenance")
    entities = sorted(COUNTRIES)
    years = [str(y) for y in range(1960, 2026)]
    if data["entities"] != entities or data["years"] != years or set(data["series"]) != set(INDICATORS):
        raise ValueError("WDI scope differs from reviewed atlas entities or years")
    if data.get("absent_source_entities") != ["VAT"]:
        raise ValueError("WDI absent source entity declaration differs from reviewed source")
    for series in data["series"].values():
        if series.get("License Type") != "CC BY-4.0" or series.get("Periodicity") != "Annual":
            raise ValueError("WDI series license or frequency mismatch")
    keys = set()
    rows = []
    for r in data["rows"]:
        key = (r["iso3"], r["indicator"])
        if key in keys or key[0] not in entities or key[1] not in INDICATORS or len(r["values"]) != len(years):
            raise ValueError("Invalid or duplicated WDI row")
        keys.add(key)
        for year, value in zip(years, r["values"]):
            if not isinstance(value, str) or (value and not math.isfinite(float(value))):
                raise ValueError("Invalid WDI numeric cell")
            rows.append(dict(iso3=key[0], country=r["country"], indicator=key[1], indicator_name=data["series"][key[1]]["Indicator Name"], year=year, value=value, unit=INDICATORS[key[1]], missing_status="source_empty" if value == "" else "source_value", source=meta["organization"] + " — " + meta["dataset"], **{k:meta[k] for k in ("source_url", "license", "license_url", "source_sha256", "citation", "changes", "scope")}))
    if keys != {(e, i) for e in entities if e != "VAT" for i in INDICATORS}:
        raise ValueError("Incomplete WDI extract")
    with (Path(output) / OUTPUT).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r:(r["indicator"], r["iso3"], r["year"])))
    return len(rows)
