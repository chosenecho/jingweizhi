# Sentinel-2 civilian pixel measurements

`estimates.json` contains three measured fixed patches for one low-cloud acquisition each: a Tokyo urban/water patch, Rotterdam river and urban area, and a Phoenix urban/lake patch. Their names identify a nearby catalog context, not a facility boundary. No facility status, capacity, or military inference is made.

Each GeoTIFF contains aligned B03, B08 and nearest-neighbor SCL windows. STAC item snapshots and product XML snapshots are saved beside them. SHA-256 values in the estimates permit checking pixels and metadata. Processing verified BOA quantification 10000 and B03/B08 additive offset -1000 from the product XML. B03/B08 reflectance is DN/10000-0.1. SCL 4/5/6 are vegetation, bare ground and water. SCL 7 (unclassified) is included, which can reduce thematic reliability.

NDWI greater than zero is a candidate index only. Threshold sensitivity at -0.1, 0 and 0.1 is included. Valid area excludes masked pixels, so candidate area and percentages describe only valid pixels. Scene cloud percentage is a tile-wide estimate. The requested rectangles are arbitrary nearby geographic context, not airport, port or energy-site boundaries. Mixed pixels, shadow, buildings, turbid water, negative reflectance and classification errors remain. Values are uncalibrated and require human review.

The original Rotterdam pilot is hash-pinned and retains its float64 threshold boundary behavior for compatibility. The batch uses integer comparisons to avoid floating point threshold drift. Downloaded batch contains three scenes because signed remote COG requests failed for other attempted acquisition dates.

Verify offline with `python -B remote_sensing_batch.py` and `python -B test_remote_sensing.py --pixels`. Acquire selected scenes with `python -B remote_sensing_batch.py --acquire`.
