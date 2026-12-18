# 离线栅格选区统计

`src.jingweizhi.geography.map_raster.summarize` 对单波段 GeoTIFF 与 GeoJSON Polygon/MultiPolygon 计算离线选区统计。它不请求网络，也不重采样栅格。选区规则是像元中心落入多边形，洞不计入。边界仅以该规则离散化，不做像元面积相交比例分摊。浏览器选区面积另由 MapSpatial 使用平均半径球面近似计算，支持非接触的多个部件及孔洞求和扣除，不是栅格有效覆盖面积，也不是椭球测地面积。

## 当前可核对的数据

- `world_elevation.tif` 是 ETOPO 2022 汇总产品，WGS84 经纬度，全球 7.5 角分网格，单波段 int16，NoData 为 -32768，值为米。陆地掩膜外为 NoData。ETOPO 来源及衍生处理说明见 `src/jingweizhi/geography/terrain.py` 和资料页，ETOPO 2022 DOI 10.25921/fd45-gt74。衍生栅格许可与 Natural Earth 陆地掩膜应随实际分发包继续核验。
- `jp_terrain.tif` 是同源高程裁剪，WGS84，60 角秒，int16，NoData -32768，值为米。
- `jp_population_grid.tif` 是 WorldPop R2025A、2025 年日本 30 角秒估计，WGS84，float32，NoData -99999。生成描述称每格估计人数，未经国势调查校准。资料页说明 WorldPop R2025A 的数据系列、DOI 10.5258/SOTON/WP00845，以及 CC BY 4.0 和特定衍生资料可能适用的 ODbL 条款。使用具体文件前仍须按 WorldPop 许可说明核实再分发条件。
- 当前检查到的发布栅格没有全球人口密度 GeoTIFF。`world_elevation.tif` 及日本两类 GeoTIFF 位于生成站点产物，不等于已登记为正式输入或完整离线扩展包。

## 调用

```python
from src.jingweizhi.geography.map_raster import summarize

result = summarize(
    raster_path,
    geojson_polygon,
    quantity="population_per_cell",
    unit="persons/cell",
    source="WorldPop R2025A",
    date="2025",
    license="按本次发布核验后的许可说明填写",
)
```

人口结果把有效像元的每格人数直接相加，返回模型估计值，单位为人。不要把人数/像元当成人口密度，也不要称作普查人数。高程结果按像元中心样本计算球面像元面积加权平均，单位米。结果同时返回选中、有效、缺失像元数和 `pixel_center` 方法标识。输入必须提供来源、日期和许可字符串，它们随结果返回以供 UI 逐项呈现。

实现限定单波段、北向上、EPSG:4326 栅格。拒绝跨日期变更线的单个几何，调用方应拆分后分别统计并合并可加总量。越界、无有效像元或完全落在栅格外时返回空值，不能显示为零。NoData 统计为缺失像元。函数不估计栅格范围外的值，不以覆盖区内比例外推总体。

## 验收

运行 `python -X utf8 -m unittest tests.unit.test_map_raster -v`。合成 GeoTIFF 测试覆盖精确人口像元求和、NoData、洞、范围外与无中心像元、高纬球面面积权重、错误单位和跨日期变更线拒绝。测试不代表真实数据的地理准确度或许可通过。

## 静态站点接入

首页已接入全球陆地高程和日本人口格网的离线选区统计。构建模块 `src/jingweizhi/geography/map_raster_tiles.py` 将站点 GeoTIFF 转为 `map-raster-index.js` 和脚本切片，浏览器直接读取这些资源，无需统计服务。Python `summarize` 保留为本地分析入口，浏览器使用 `web/shared/map-raster-ui.js` 独立计算。

页面呈现方法、资料日期、许可、有效与缺失像元数。人口结果为有效像元人数求和，高程为球面像元面积加权平均。像元中心规则、NoData 和不外推原则与本地分析一致。浏览器按批次让出主线程，切片加载并发上限为 4，支持取消并防止旧查询结果覆盖新查询。查询及快照比较仍受输入覆盖、时间与单位限制。

`manage.py assemble` 复用快照中经哈希核对的栅格索引和切片，不重建 GeoTIFF 切片，也不要求安装 NumPy 或 Rasterio。旧快照缺少索引时生成空数据集索引，页面显示未提供可用栅格。需要更新栅格时应由构建流程显式生成并验证。

`work/map-platform-integrated-final` 中的真实发布栅格已通过 HTTP 与完全断网 file:// 固定样本检查。可运行 `python -X utf8 tests/integration/map_raster_observation_browser.py work/map-platform-integrated-final --executable <Chromium路径>` 重放浏览器检查，使用 `node --test tests/map-raster.test.cjs` 检查浏览器算法。通过固定样本不代表地理准确度、全球覆盖或许可审核通过。

全球人口栅格尚未接入。当前网页提供日本 WorldPop 模型格网统计。扩展前需审查并登记合适的人口来源、体积、许可和发布范围。WorldPop、ETOPO 衍生资料及掩膜的再分发条件仍需在完整发行前单独核对。v5 已通过本地 HTTP 和完全断网 file:// 栅格及历史容量观测检查。本批尚未生成新的发行包。

## v9 至 v11 输入复核

已验证原件与 sources.json 中的 3 个 SHA256，逐项重算 276 个高程分片和 630 个人口分片，包含掩膜、无数据和切片坐标步长。v9 的全部 13,752,828 个像元与对应产品一致，分片无遗漏或重复。校验采用原始 60 角秒 ETOPO 2022 表面高程、平均重采样及站点 world.geojson 掩膜，日本人口对照原始 GeoTIFF。

[NOAA NCEI 的 ETOPO 2022 元数据](https://www.ncei.noaa.gov/access/metadata/landing-page/bin/iso?id=gov.noaa.ngdc.mgg.dem%3Aetopo_2022)列明 CC0 1.0、责任及引用说明，保留 DOI 10.25921/fd45-gt74 和获取日期。[Natural Earth 条款](https://www.naturalearthdata.com/about/terms-of-use/)将地图数据列为公有领域。[WorldPop 系列页](https://hub.worldpop.org/geodata/summary?id=80031)区分 CC BY 4.0 和特定衍生数据的 ODbL。日本文件上游派生链及公开发行时适用的许可、署名仍需独立核查。本轮仅本地验证。
