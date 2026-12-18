"""Generate optional file:// compatible raster scripts from verified site GeoTIFFs."""

import hashlib
import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.windows import Window

from . import map_population as pop
from . import map_night as night

SPECS = [
    (
        "elevation",
        "world_elevation.tif",
        "全球陆地高程",
        "elevation",
        "m",
        "ETOPO 2022，Natural Earth 陆地掩膜",
        "2022",
        "NOAA 公开数据，Natural Earth 公共领域",
    ),
    (
        "population-jpn",
        "jp_population_grid.tif",
        "日本模型人口",
        "population_per_cell",
        "persons/cell",
        "WorldPop R2025A v1 · UN-adjusted constrained · " + pop.DOI,
        "2025",
        pop.LICENSE,
    ),
]


def _write_tile(site, key, tile):
    file = "map-raster-" + key + ".js"
    (site / file).write_text(
        "globalThis.MAP_RASTER_TILES=globalThis.MAP_RASTER_TILES||{};globalThis.MAP_RASTER_TILES["
        + json.dumps(key) + "]="
        + json.dumps(tile, separators=(",", ":"), allow_nan=False) + ";",
        encoding="utf8",
    )
    return dict(key=key, file=file, bounds=[
        tile["west"], tile["north"] + tile["height"] * tile["dy"],
        tile["west"] + tile["width"] * tile["dx"], tile["north"],
    ])


def _population_tiles(site, tile_size):
    data = json.loads(pop.CURATED.read_bytes())
    pop.validate(data)
    height, width = pop.SHAPE
    values = np.full(pop.SHAPE, None, dtype=object)
    counts = np.zeros(pop.SHAPE, dtype=np.int32)
    for i, value, count in data["cells"]:
        values.flat[i] = value
        counts.flat[i] = count
    # When the detailed Japan layer is present, draw only the non-Japan
    # remainder of mixed cells. Statistics still use the original world totals.
    japan_path = site / "jp_population_grid.tif"
    if japan_path.exists():
        # The site TIFF has different compression from the original file.
        national = np.zeros(pop.SHAPE)
        valid = np.zeros(pop.SHAPE, dtype=np.int32)
        pop.add_country(japan_path, national, valid)
        if (np.count_nonzero(valid) != len(data["japan"])
                or any(valid.flat[i] != count or not np.isclose(national.flat[i], value, rtol=1e-13)
                       for i, value, count in data["japan"])):
            raise ValueError("Japan layer does not match WorldPop country release")
    japan = {}
    for i, value, count in data["japan"]:
        r, c = divmod(i, width)
        if count > counts.flat[i] or value > values.flat[i]:
            raise ValueError("Japan exceeds global population")
        remainder = None if count == counts.flat[i] else values.flat[i] - value
        japan.setdefault((r//tile_size, c//tile_size), []).append((r, c, remainder))
    chunks = []
    for row in range(0, height, tile_size):
        for col in range(0, width, tile_size):
            window = np.s_[row:row+tile_size, col:col+tile_size]
            a = values[window]
            tile = dict(width=a.shape[1], height=a.shape[0], west=-180+col*.25,
                        north=84-row*.25, dx=.25, dy=-.25, values=a.ravel().tolist(),
                        contributions=counts[window].ravel().tolist())
            replacements = japan.get((row//tile_size, col//tile_size))
            if replacements:
                tile["withoutJapan"] = {str((r-row)*a.shape[1]+c-col): n for r, c, n in replacements}
            chunks.append(_write_tile(site, f"population-world-{row}-{col}", tile))
    return dict(id="population-world", label="全球模型人口（项目范围）",
                quantity=data["quantity"], unit="persons/cell",
                source="WorldPop R2025A v1 · UN-adjusted constrained · " + data["doi"],
                date=str(data["year"]), license=data["license"],
                method="分区原始 30 角秒有效像元按 30 × 30 求和，选区按汇总格中心判断。"
                       "跨界格仅含项目范围内估计值，小范围请注意格网尺度。日本精细格网单独查询，不可相加。",
                resolution=[.25, .25], bounds=data["bounds"], sha256=pop.sha(pop.CURATED),
                chunks=chunks, sources=data["sources"], retrieved=data["retrieved"])


def _night_tiles(site, tile_size):
    if night.sha(site / "world.geojson") != night.MASK_SHA:
        raise ValueError("night layer requires the v11 world mask")
    grid = night.read_grid()
    chunks = []
    for row in range(0, grid.shape[0], tile_size):
        for col in range(0, grid.shape[1], tile_size):
            a = grid[row:row+tile_size, col:col+tile_size]
            values = a.astype(object)
            values[a < 0] = None
            tile = dict(width=a.shape[1], height=a.shape[0], west=-180+col/10,
                        north=90-row/10, dx=.1, dy=-.1, values=values.ravel().tolist())
            chunk = _write_tile(site, f"night-{row}-{col}", tile)
            if not (a >= 0).any():
                chunk["visible"] = None
            chunks.append(chunk)
    return dict(**night.META, sha256=night.sha(night.CURATED), chunks=chunks)


def build_raster_tiles(site, tile_size=128):
    site = Path(site)
    if not isinstance(tile_size, int) or tile_size < 1:
        raise ValueError("positive tile size required")
    files = []
    datasets = []
    dump = lambda x: json.dumps(
        x, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    for id, name, label, quantity, unit, source, date, license in SPECS:
        path = site / name
        if not path.exists():
            continue
        chunks = []
        with rasterio.open(path) as ds:
            t = ds.transform
            if (
                ds.crs is None
                or ds.crs.to_epsg() != 4326
                or ds.count != 1
                or t.a <= 0
                or t.e >= 0
                or t.b
                or t.d
                or ds.nodata is None
            ):
                raise ValueError("unsupported raster " + name)
            for row in range(0, ds.height, tile_size):
                for col in range(0, ds.width, tile_size):
                    window = Window(
                        col,
                        row,
                        min(tile_size, ds.width - col),
                        min(tile_size, ds.height - row),
                    )
                    a = ds.read(1, window=window, masked=True)
                    valid = ~np.ma.getmaskarray(a) & np.isfinite(a.data)
                    if quantity == "population_per_cell" and (a.data[valid] < 0).any():
                        raise ValueError("negative population")
                    key = f"{id}-{row}-{col}"
                    values = [
                        float(v) if ok else None
                        for v, ok in zip(a.data.ravel(), valid.ravel())
                    ]
                    tile = dict(
                        width=a.shape[1],
                        height=a.shape[0],
                        west=t.c + col * t.a,
                        north=t.f + row * t.e,
                        dx=t.a,
                        dy=t.e,
                        values=values,
                    )
                    chunk = _write_tile(site, key, tile)
                    if id == "population-jpn":
                        rr, cc = np.nonzero(valid)
                        chunk["visible"] = ([tile["west"]+int(cc.min())*t.a,
                                             tile["north"]+(int(rr.max())+1)*t.e,
                                             tile["west"]+(int(cc.max())+1)*t.a,
                                             tile["north"]+int(rr.min())*t.e] if rr.size else None)
                    files.append(chunk["file"])
                    chunks.append(chunk)
            datasets.append(
                dict(
                    id=id,
                    label=label,
                    quantity=quantity,
                    unit=unit,
                    source=source,
                    date=date,
                    license=license,
                    resolution=[t.a, -t.e],
                    bounds=list(ds.bounds),
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    chunks=chunks,
                )
            )
    world = _population_tiles(site, tile_size)
    datasets.append(world)
    files.extend(c["file"] for c in world["chunks"])
    lights = _night_tiles(site, tile_size)
    datasets.append(lights)
    files.extend(c["file"] for c in lights["chunks"])
    (site / "map-raster-index.js").write_text(
        "globalThis.MAP_RASTER_INDEX=" + dump(dict(version=1, datasets=datasets)) + ";",
        encoding="utf8",
    )
    return ["map-raster-index.js"] + files
