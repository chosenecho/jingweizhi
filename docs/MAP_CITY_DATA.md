# 城市点数据模块

`src/jingweizhi/geography/map_cities.py` 从本地核验的 ROR v2.16 快照中提取组织所在地关联的 GeoNames 城市点。稳定对象标识沿用 `geonames:<GeoNames ID>`，国家二字母代码和经纬度来自 ROR 快照内嵌的 `geonames_details`，`host` 沿用正式目录的国家实体代码。仅采纳正式目录已收录的 ROR 组织且城市名称与目录一致的地点。同一 GeoNames 城市由多个组织引用时合并为一个点，并保留 ROR 组织 ID 列表。对于同一 GeoNames ID 但名称、国家或坐标冲突的记录，排除该 ID 并列入冲突清单供人工核查。

这不是完整城市名录。覆盖范围仅限该 ROR 快照中出现的组织所在地城市，不应据此统计全球城市总量。GeoNames ID 表明来源关联，不表示本模块读取或独立核验了 GeoNames 原始数据库。当前快照没有人口观测，因此人口值、日期及来源均为空，不得推导或填造。

## 来源与许可

- 来源为本地文件 `research/round6/ror.raw`，ROR 数据版本 `v2.16 · 2026-11-19`，获取日期 `2026-12-14`。
- DOI 页面为 <https://doi.org/10.5281/zenodo.24378467>。
- 许可为 CC0 1.0，<https://creativecommons.org/publicdomain/zero/1.0/>。
- 模块在读取快照时核对 SHA-256 `40bdfe53bcf8c5216ce9f1af35ab07b4851aa6083738654ac6c570834f98136b`，输出也记录实际摘要。
- 坐标精度描述为城市中心概略位置，不作为行政区边界或组织具体地址。

## 接口和缺口

调用 `build(source=DEFAULT_SOURCE, expected_sha256=ROR_SHA256)` 返回含 `schema_version`、覆盖说明和稳定排序 `records` 的字典。可向 `source` 传入测试或其他本地快照，生产集成应保留摘要校验。人口字段明确保留空值及空日期、来源字段，等待另行审核的权威统计来源接入。

使用现有快照和正式目录实际运行得到 19,864 条地点记录，另有 308 个存在冲突的 GeoNames ID 被排除。该数字是本次快照结果，不代表全球覆盖。

目前没有在正式输入中找到 GeoNames 原始城市人口数据文件。后续接入人口须逐条保留来源、观测/参考日期及许可，不可将下载日期视为人口日期。`data/curated/map-cities.json` 是经本地 ROR 快照校验后生成的正式地图输入，日常 `map_platform.build()` 读取该文件和地点类型审核表，不读取 `research/`。文件缺失时城市层为空，既有目录构建继续工作。地图分片将城市输出为独立“城市”分类，ID 保持 GeoNames ID，国家实体代码使用正式目录中 ROR 记录的 `host`，另保留来源国家二字母代码、坐标、许可、日期及 ROR 组织关联。coverage 中 `city_points`、`city_conflicting_ids`、`directory_source_records` 与目录原有来源记录、对象数分别报告；总记录数包含城市点，解释文字避免把两类记录混为设施数。城市图层随地图分片生成。

## v11 国家或地区级地点校验

2026-12-14 核对 [GeoNames 国家或地区表](https://download.geonames.org/export/dump/countryInfo.txt)。[数据说明及许可](https://download.geonames.org/export/dump/readme.txt)为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本项目提取 ISO、geonameid 两列与 ROR 地点的 ID 交集，原表 SHA256 为 79f8f59ea01cbb40438bf1856dd6c2ff201f03f8fc72d0530b2646aaf603ef04。正式输入 data/curated/map-location-types.json 只含 27 个匹配关系及来源，v4 输入清单锁定。此分类校验与 ROR 的 CC0 来源分开。

例如 geonames:1861060 指向日本。此前将其显示成东京附近的一座城市，会让区域内对象计数偏高。v11 保留全部 19,864 个稳定 ID，原图层键仍为“城市”，显示名改为“城市与地区关联”。其中 19,837 条仍以 ROR 地点概略点展示，27 条国家或地区记录没有城市级位置。另有 53 条科研组织来源只给出这些国家或地区 ID，也不用于点位、测距与空间统计。目录、来源及无坐标筛选继续可查。未按重名或坐标相同自动合并或排除。其余地点的城市、行政区、街区等具体类型仍需继续核对。

更新 ROR 数据后，重新从 GeoNames 原始表跳过注释和空行，按制表符分隔，取第 17 列 geonameid 与地点输入的 geonames_id 精确相交，以第 1 列 ISO 复核国家关联，登记新的原表 SHA256、日期与许可。随后运行 lock-inputs 生成新锁，保留旧锁。再次集成并验证国家级记录的查询、导出和位置缺失语义。
