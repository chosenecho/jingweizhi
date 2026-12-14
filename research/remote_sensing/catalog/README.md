# 民用遥感候选场景

2026-12-14 从 Microsoft Planetary Computer 获取 15 个窗口的 Sentinel-2 L2A 元数据。涉及六大洲 12 国，机场、港口、太阳能园区各五处。入选 74 景，观测日从 2025-09-04 到 2025-12-31。德班港有四个日期，其余各五个。未下载影像或核实设施边界。

## 复算

在项目根目录使用 Python 3.10+、requests、Shapely。`python -B remote_sensing.py --verify` 离线解压 sources 文件并对照响应摘要，重新选取记录并逐字节比较 scenes.json。`python -B remote_sensing.py` 在线刷新本目录，原试点 stac-scenes.json 保持独立。网络请求最多尝试三次。服务端更新可能改变结果。

每个 searches 条目保存 POST 请求体、UTC 获取时间和响应文件名。source_sha256 对应解压后的 HTTP 响应正文，metadata_sha256 对应搜索结果中完整单个 Feature 的 Python JSON 序列化字节（UTF-8、键排序、无多余空白、ensure_ascii=False）。scene_key 由目标 id 和 item_id 用冒号连接。

按 WGS84 西南东北经纬度查询 2025 全年，整景云量低于 20%，仅取第一页最多 24 景。服务端和本地均按观测时间降序、同一时刻按 item_id 升序。用有效 geometry 的 covers 检查目标窗口，排除仅部分相交的场景。每个 UTC 日取首条合格场景，最多五天。偏向较晚日期，不能代表全年变化。target_bbox 是手选窗口，bbox 是场景外包框，二者均不能用于推算设施面积。B04 的 10 米采样间距不保证定位精度，局部仍可能有云或空值。预览链接取自 rendered_preview，未验证在线可用性。

## 使用条款核对（2026-12-14）

[微软集合](https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-2-l2a) 标记 proprietary，列出 ESA 为生产和许可方、Esri 为处理方、Microsoft 为托管和处理方。该字段不足以推断所有 Sentinel 数据受限。托管、渲染预览及衍生资产的再分发需要另核相应条款。

[Copernicus Data Space 条款](https://dataspace.copernicus.eu/terms-and-conditions) 明确 Sentinel 数据免费、完整、开放，适用其链接的[法律声明](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice)。公开传播原数据须注明 “Copernicus Sentinel data 2025”，修改后注明 “Contains modified Copernicus Sentinel data 2025”。年份随数据年份调整。声明还包含免责条件。核对时 PDF SHA-256 为 `fa2955ff48a1d82e77fc7296d63681670ecdb9d2811a0505ae60d0683b62fa64`。
