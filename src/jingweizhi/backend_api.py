"""Read-only query facade over a generated static site.

Run python -m src.jingweizhi.backend_api --site PATH countries for a JSON
query. Files are loaded on demand and never changed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

_EXCLUDED_COUNTRIES = {"CHN", "HKG", "MAC", "TWN"}


def _read_json_js(path: Path) -> Any:
    """Read JSON or a simple JavaScript assignment containing JSON."""
    if not path.is_file():
        raise FileNotFoundError(f"Required site artifact is missing: {path.name} ({path})")
    raw = path.read_text(encoding="utf-8-sig")
    if path.suffix == ".json":
        return json.loads(raw)
    match = re.match(r"\s*(?:const|let|var)\s+[\w$]+\s*=\s*", raw)
    if match:
        raw = raw[match.end():]
    elif "=" in raw:
        raw = raw.split("=", 1)[1]
    return json.loads(raw.strip().removesuffix(";").strip())


class Backend:
    """Query countries, strength indicators, and generated map objects."""

    def __init__(self, site: str | Path):
        self.site = Path(site).expanduser().resolve()
        self._cache: dict[str, Any] = {}
        self._map_cache: list[dict[str, Any]] | None = None

    def _load(self, filename: str) -> Any:
        if filename not in self._cache:
            self._cache[filename] = _read_json_js(self.site / filename)
        return self._cache[filename]

    @staticmethod
    def _name(names: Any, code: str) -> str:
        value = names.get(code, code)
        return str(value[0] if isinstance(value, list) and value else value)

    @staticmethod
    def _page(rows: list[dict[str, Any]], limit: int | None, offset: int) -> list[dict[str, Any]]:
        if offset < 0:
            raise ValueError("offset must be >= 0")
        if limit is not None and limit < 0:
            raise ValueError("limit must be >= 0")
        return rows[offset:] if limit is None else rows[offset:offset + limit]

    def _nations(self) -> dict[str, Any]:
        return self._load("nations.js")

    def countries(self, limit: int | None = None, *, offset: int = 0,
                  name: str | None = None) -> list[dict[str, Any]]:
        data = self._nations()
        entities = data.get("ent", {})
        observed = {code for code, metrics in data.get("obs", {}).items()
                    if any(isinstance(years, dict) and years for years in metrics.values())}
        for metric in self._catalog().get("extra", []):
            observed.update(cell[0] for cell in metric.get("values", [])
                            if len(cell) >= 3 and cell[2] is not None and cell[0] not in _EXCLUDED_COUNTRIES)
        query = name.casefold() if name else None
        rows = []
        for code, label in sorted(entities.items()):
            if code in _EXCLUDED_COUNTRIES or code not in observed:
                continue
            display = self._name(entities, code)
            candidates = [display, code, *(label if isinstance(label, list) else [label])]
            if query and not any(query in str(candidate).casefold() for candidate in candidates):
                continue
            geo = data.get("geo", {}).get(code, [])
            rows.append({"id": code, "name": display,
                         **({"mapped": bool(geo[0])} if len(geo) > 0 else {}),
                         **({"region": geo[1]} if len(geo) > 1 else {}),
                         **({"income_group": geo[2]} if len(geo) > 2 else {})})
        return self._page(rows, limit, offset)

    def _catalog(self) -> dict[str, Any]:
        data = self._load("strength-data.js")
        if not isinstance(data, dict) or not isinstance(data.get("metrics"), dict):
            raise ValueError("Invalid strength-data.js: expected a metrics object")
        return data

    def indicators(self, limit: int | None = None, *, offset: int = 0,
                   name: str | None = None, domain: str | int | None = None) -> list[dict[str, Any]]:
        data = self._catalog()
        metrics = data["metrics"]
        domains = data.get("domains", [])
        extra = {row.get("id"): row for row in data.get("extra", []) if isinstance(row, dict)}
        nation_metrics = self._nations().get("metrics", {})
        query = name.casefold() if name else None
        rows = []
        for code in sorted(set(metrics) | set(extra)):
            metric = metrics.get(code, {})
            details = {**nation_metrics.get(code, {}), **extra.get(code, {})}
            if not metric:
                metric = {key: details[key] for key in ("domain", "label", "unit", "en") if key in details}
            if not isinstance(metric, dict):
                continue
            domain_id = metric.get("domain")
            domain_name = domains[domain_id] if isinstance(domain_id, int) and 0 <= domain_id < len(domains) else domain_id
            if domain is not None and str(domain).casefold() not in {str(domain_id).casefold(), str(domain_name).casefold()}:
                continue
            label = str(metric.get("label", code))
            if query and query not in (label + " " + str(metric.get("en", "")) + " " + code).casefold():
                continue
            rows.append({"id": code, **{key: value for key, value in metric.items()
                          if key in ("domain", "label", "unit", "en", "topic", "core", "reading", "years", "excluded", "missingNotes")},
                         "domain_label": domain_name,
                         **{key: details[key] for key in ("source", "source_id", "provider", "url", "terms", "terms_url", "release", "description", "license", "sha", "file") if key in details}})
        return self._page(rows, limit, offset)

    def _observation_tables(self) -> tuple[dict[str, Any], dict[str, Any]]:
        data = self._nations()
        # Copy before adding extension observations to avoid mutating the cache.
        base = {country: {metric: dict(years) for metric, years in metrics.items()}
                for country, metrics in data.get("obs", {}).items()}
        flags = {country: {metric: dict(years) for metric, years in metrics.items()}
                 for country, metrics in data.get("flags", {}).items()}
        for item in self._catalog().get("extra", []):
            for cell in item.get("values", []):
                if len(cell) < 3 or cell[0] in _EXCLUDED_COUNTRIES:
                    continue
                code, year, value = cell[:3]
                base.setdefault(code, {}).setdefault(item["id"], {})[str(year)] = value
                if len(cell) > 3 and cell[3]:
                    flags.setdefault(code, {}).setdefault(item["id"], {})[str(year)] = cell[3]
        return base, flags

    def country(self, country_id: str) -> dict[str, Any] | None:
        data = self._nations()
        entities = data.get("ent", {})
        if country_id in _EXCLUDED_COUNTRIES or country_id not in entities:
            return None
        observations, flags = self._observation_tables()
        obs = {metric: dict(years) for metric, years in observations.get(country_id, {}).items()}
        notes = {metric: dict(years) for metric, years in flags.get(country_id, {}).items()}
        indicators = {}
        for metric, metric_data in self._catalog()["metrics"].items():
            if metric not in obs and country_id not in metric_data.get("excluded", {}):
                continue
            ranks = {}
            for mode, rows in metric_data.get("rankings", {}).items():
                row = next((row for row in rows if row.get("id") == country_id), None)
                if row:
                    ranks[mode] = {key: row.get(key) for key in ("rank", "year", "value", "flag") if key in row}
            excluded = metric_data.get("excluded", {}).get(country_id, {})
            if ranks or excluded:
                indicators[metric] = {"rankings": ranks, "excluded": dict(excluded)}
        geo = data.get("geo", {}).get(country_id, [])
        result = {"id": country_id, "name": self._name(entities, country_id),
                  "observations": obs, "flags": notes, "indicators": indicators}
        if len(geo) > 0: result["mapped"] = bool(geo[0])
        if len(geo) > 1: result["region"] = geo[1]
        if len(geo) > 2: result["income_group"] = geo[2]
        return result

    def indicator(self, indicator_id: str) -> dict[str, Any] | None:
        catalog = self._catalog()
        metric = catalog["metrics"].get(indicator_id)
        extra = next((item for item in catalog.get("extra", []) if item.get("id") == indicator_id), None)
        if metric is None and extra is None:
            return None
        metric = metric or {}
        rows = self.indicators()
        result = next(row for row in rows if row["id"] == indicator_id)
        result.update({key: metric[key] for key in ("latest", "rankings", "years", "topic", "core", "reading") if key in metric})
        nation_metric = self._nations().get("metrics", {}).get(indicator_id)
        result["metadata"] = dict(nation_metric) if isinstance(nation_metric, dict) else {}
        if extra:
            result["metadata"].update({key: value for key, value in extra.items() if key not in result["metadata"]})
        details = {**(nation_metric or {}), **(extra or {})}
        values: dict[str, dict[str, Any]] = {}
        flags: dict[str, dict[str, Any]] = {}
        nations = self._nations()
        for country, by_metric in nations.get("obs", {}).items():
            if country not in _EXCLUDED_COUNTRIES and indicator_id in by_metric:
                values[country] = dict(by_metric[indicator_id])
                cell_flags = nations.get("flags", {}).get(country, {}).get(indicator_id, {})
                if cell_flags:
                    flags[country] = dict(cell_flags)
        for cell in details.get("values", []):
            if len(cell) < 3 or cell[0] in _EXCLUDED_COUNTRIES:
                continue
            country, year, value = cell[:3]
            values.setdefault(country, {})[str(year)] = value
            if len(cell) > 3 and cell[3]:
                flags.setdefault(country, {})[str(year)] = cell[3]
        result["values"] = values
        result["flags"] = flags
        result["excluded"] = {country: dict(years) for country, years in metric.get("excluded", {}).items()
                              if country not in _EXCLUDED_COUNTRIES}
        result["missingNotes"] = {country: {year: dict(note) for year, note in years.items()}
                                  for country, years in metric.get("missingNotes", {}).items()
                                  if country not in _EXCLUDED_COUNTRIES}
        result["latest"] = {country: dict(point) for country, point in result.get("latest", {}).items()
                            if country not in _EXCLUDED_COUNTRIES}
        result["rankings"] = {mode: [dict(row) for row in ranking if row.get("id") not in _EXCLUDED_COUNTRIES]
                              for mode, ranking in result.get("rankings", {}).items()}
        result["source"] = details.get("source")
        result["source_url"] = details.get("url")
        return result

    def _map_index(self) -> dict[str, Any]:
        data = self._load("map-platform-index.js")
        if not isinstance(data, dict) or not isinstance(data.get("chunks"), list):
            raise ValueError("Invalid map-platform-index.js: expected chunks")
        return data

    @staticmethod
    def _read_map_chunk(path: Path) -> list[dict[str, Any]]:
        if not path.is_file():
            raise FileNotFoundError(f"Required site artifact is missing: {path.name} ({path})")
        text = path.read_text(encoding="utf-8-sig")
        marker = "MAP_PLATFORM_CHUNKS"
        start = text.find(marker)
        if start < 0:
            raise ValueError(f"Invalid map chunk: {path.name} has no MAP_PLATFORM_CHUNKS assignment")
        assign = text.find("=", start)
        key_start = text.find("[", assign)
        key_end = text.find("]", key_start)
        payload_start = text.find("=", key_end) + 1
        payload = text[payload_start:].strip().removesuffix(";").strip()
        value = json.loads(payload)
        if not isinstance(value, list):
            raise ValueError(f"Invalid map chunk: {path.name} does not contain an object list")
        return value

    def _map_rows(self) -> list[dict[str, Any]]:
        if self._map_cache is None:
            rows = []
            for chunk in self._map_index()["chunks"]:
                for row in self._read_map_chunk(self.site / chunk["file"]):
                    if row.get("country") in _EXCLUDED_COUNTRIES or row.get("properties", {}).get("host") in _EXCLUDED_COUNTRIES:
                        continue
                    rows.append(row)
            self._map_cache = rows
        return self._map_cache

    def map_objects(self, limit: int | None = None, *, offset: int = 0, country: str | None = None,
                    category: str | None = None, name: str | None = None) -> list[dict[str, Any]]:
        query = name.casefold() if name else None
        rows = [row for row in self._map_rows()
                if (country is None or row.get("country") == country)
                and (category is None or row.get("category") == category)
                and (query is None or query in str(row.get("name", "")).casefold())]
        return self._page(rows, limit, offset)

    def map_object(self, object_id: str) -> dict[str, Any] | None:
        return next((row for row in self._map_rows() if row.get("id") == object_id), None)


def open_backend(site: str | Path) -> Backend:
    return Backend(site)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Query an existing generated Jingweizhi site")
    parser.add_argument("--site", required=True, help="Path to a generated site directory")
    sub = parser.add_subparsers(dest="query", required=True)
    for name in ("countries", "indicators", "objects"):
        command = sub.add_parser(name)
        command.add_argument("--limit", type=int)
        command.add_argument("--offset", type=int, default=0)
        if name == "countries": command.add_argument("--name")
        if name == "indicators":
            command.add_argument("--name")
            command.add_argument("--domain")
        if name == "objects":
            command.add_argument("--country")
            command.add_argument("--category")
            command.add_argument("--name")
    for name in ("country", "indicator", "object"):
        command = sub.add_parser(name)
        command.add_argument("id")
        if name == "indicator":
            command.add_argument("--limit", type=int, help="Accepted for consistency, detail results remain complete")
    args = parser.parse_args(argv)
    api = Backend(args.site)
    try:
        if args.query == "countries": result = api.countries(args.limit, offset=args.offset, name=args.name)
        elif args.query == "indicators": result = api.indicators(args.limit, offset=args.offset, name=args.name, domain=args.domain)
        elif args.query == "objects": result = api.map_objects(args.limit, offset=args.offset, country=args.country, category=args.category, name=args.name)
        elif args.query == "country": result = api.country(args.id)
        elif args.query == "indicator": result = api.indicator(args.id)
        else: result = api.map_object(args.id)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
