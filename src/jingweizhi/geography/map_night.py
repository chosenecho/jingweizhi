"""Import the NASA Black Marble display image separately from offline builds."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import zlib

import numpy as np
import rasterio
from rasterio.features import geometry_mask
from rasterio.transform import from_origin

from ..common.paths import ROOT

CURATED = ROOT / "data/curated/map-night.json"
SHAPE = (1800, 3600)
SOURCE_SHA = "35fd04c07eb69605e037ecca8f7ce43442a4a109bcac3a84df713661455c1ec8"
MASK_SHA = "d42baae75a4de68b5dc8c19b9f1bad388508a145cc1cfb79779fdd6bc51415a5"
META = dict(
    id="night", label="夜间灯光", quantity="display_gray", unit="gray8", visualOnly=True,
    source="NASA Earth Observatory · Black Marble 2016 Grayscale",
    url="https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/",
    original="https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/"
             "144000/144897/BlackMarble_2016_01deg_gray_geo.tif",
    originalSha256=SOURCE_SHA, maskSha256=MASK_SHA, date="2016", retrieved="2026-12-14",
    license="NASA Earth Science 允许无另注版权的图像再利用，注明 NASA，"
            "https://science.nasa.gov/earth/faq/ · Natural Earth 公共领域",
    method="RGB 三通道相同，取单通道原灰度，按 v11 world.geojson 像元中心掩膜，"
           "范围外无数据。灰度 0 为图像黑色，不能据此断言无灯光。仅示意，不能量化辐亮度或经济活动。",
    resolution=[0.1, 0.1], bounds=[-180, -90, 180, 90],
)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(image, world):
    if sha(image) != SOURCE_SHA or sha(world) != MASK_SHA:
        raise ValueError("unexpected Black Marble or v11 mask checksum")
    features = json.loads(world.read_bytes())["features"]
    with rasterio.open(image) as src:
        rgb = src.read()
        if (src.crs.to_epsg() != 4326 or src.shape != SHAPE or src.nodata is not None
                or src.transform != from_origin(-180, 90, .1, .1) or src.count != 3
                or rgb.dtype != np.uint8 or not np.all(rgb == rgb[0])):
            raise ValueError("unexpected grayscale GeoTIFF")
        outside = geometry_mask([f["geometry"] for f in features], SHAPE, src.transform)
    grid = rgb[0].astype("<i2")
    grid[outside] = -1
    raw = grid.tobytes()
    return dict(**META, valid=int((grid >= 0).sum()), zero=int((grid == 0).sum()),
                gridSha256=hashlib.sha256(raw).hexdigest(),
                encoding="row-major int16 LE, -1 masked, zlib + base64",
                data=base64.b64encode(zlib.compress(raw, 9)).decode("ascii"))


def read_grid():
    doc = json.loads(CURATED.read_bytes())
    raw = zlib.decompress(base64.b64decode(doc["data"], validate=True))
    grid = np.frombuffer(raw, dtype="<i2").reshape(SHAPE)
    if (any(doc[key] != value for key, value in META.items())
            or hashlib.sha256(raw).hexdigest() != doc["gridSha256"]
            or grid.min() < -1 or grid.max() > 255
            or np.count_nonzero(grid >= 0) != doc["valid"]
            or np.count_nonzero(grid == 0) != doc["zero"]):
        raise ValueError("invalid Black Marble grid")
    return grid


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("image", "world", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    data = prepare(args.image, args.world)
    with args.output.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(data, stream, ensure_ascii=False, separators=(",", ":"))
    print(data["valid"], data["zero"], data["gridSha256"], sha(args.output))
