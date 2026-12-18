# 地图数据与许可清单 · v12

本清单针对 2026-12-14 的本地研究交付。审核对象是地图采用的字段、来源声明与离线加工方式。**未取得整站再分发的独立核准，没有公开发行批次。** 研究对象、关系与栅格按 [覆盖矩阵](MAP_COVERAGE_V12.md) 及对应站点的 summary.json 计数。独立核准栏三项均为 0，表示没有另行确认的发行清单。开放许可依其自身条件有效，0 不表示所有数据均受禁止。文内的公有领域声明按所引来源及法域理解。

## 追溯方式

按对象所在图层、properties.source_id 找到 inventory.json 的 sources，核对对象上的 source_record_id、source_url 与来源原件摘要。目录省略字段由索引 sources 的 defaults 恢复。example_url 仅示该组一条链接。vector_layers、topic_sources、relations.sources 和 rasters 分别记录线面、专题、关系和格网的来源。多页航道数据的组合摘要由按文件名排序的各页十六进制摘要连接后重新计算。实际下载页哈希保留在 files 子字段。人口全球层摘要指向整理后的格网输入，分区原件另见该层 sources。站点文件摘要见顶层 files。上述摘要用途不同。

database.source_tables 保存站点已有的来源登记，database.metrics 保留逐指标条款链接及覆盖。旧库中缺许可、日期、原件摘要或单独条款的行仍为空或沿用原文，需回到提供方核验。离线核验脚本可比对成品及部分来源引用，不能证明原件仍可下载、许可未变或所有第三方权利已处理。以下区分本轮复读的提供方条款和沿用的本地证据。

## 空间数据与统计

| 来源和识别入口 | 本地用途及加工 | 许可依据与再利用条件 |
| --- | --- | --- |
| [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/) | 边界、分区、建成区、水系、交通、掩膜，按项目范围裁切和概化 | 已核对发布的地图数据为公有领域。保留 Built with Natural Earth。上游原始素材另查。 |
| [OurAirports](https://ourairports.com/data/) 和 [NGA WPI 的 Esri 镜像](https://www.arcgis.com/home/item.html?id=b04b76b94059436e93757c301c10026c) | 中大型机场与港口点 | 已核对机场数据公有领域声明。港口采用[本地项目元数据](MAP_PORTS.md)的 Public Domain 标记，保留镜像来源、无背书及不可用于导航的说明。 |
| [ROR v2.16](https://doi.org/10.5281/zenodo.24378467)、[GeoNames](https://www.geonames.org/about.html) | 科研组织和关联城市，另用国家表排除误定位 | ROR 快照按 [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) 登记。已核对 GeoNames 要求署名，单独保留 GeoNames 和[下载说明](https://download.geonames.org/export/dump/readme.txt)。官方机构交叉核验不继承 CC0。 |
| [WRI GPPD](https://datasets.wri.org/datasets/global-power-plant-database) | 历史设施与容量 | 正式输入记录 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，保留 WRI、版本、原链接、许可和筛选改动。分开核查原始贡献方的特别条款。 |
| [纽约市规划局分区](https://data.cityofnewyork.us/City-Government/Zoning-GIS-Data-Geodatabase/mm69-vrje)、[NYC Open Data](https://www.nyc.gov/opendata/get-started/FAQs) | 仅制造业相关规划区，投影转换、简化 | 采用城市开放数据声明，保留部门、版本和改动。规划用途与实地在产情况分开。 |
| [EIA](https://www.eia.gov/about/copyrights_reuse.php) | 地质区和炼油能力表 | 已核对美国政府自编信息的公开使用条件，注明 EIA、发布日期与改动。地质区保留 EIA / Enverus DrillingInfo Inc. / USGS 和包内 public use 声明。第三方受保护材料需单独许可，不包含原始钻井资料和图片。 |
| [航道](https://catalog.data.gov/dataset/national-waterway-network-lines)、[FDIC](https://catalog.data.gov/dataset/fdic-institutions-name-and-location)、[劳工部 MSHA](https://beta.dol.gov/about/notices/website-content-and-publication-practices/public-domain-copyright-trademarks-patents) | 美国航道简化线、机构点、固定矿点 | 源登记 Public Domain US，保留 USACE、BTS、FDIC、MSHA 与数据时期。劳工部明确提示第三方保留权利及不得暗示背书。元数据声明不涵盖服务平台和地图瓦片。 |
| [日本统计局](https://www.stat.go.jp/info/riyou.html)、[e-Stat](https://www.e-stat.go.jp/terms-of-use) | 农林水产省作物统计、地区经济、存款、森林和气候，经纬志提取、翻译并连接行政面 | 已核对统计局默认 PDL 1.0，e-Stat 采用政府标准利用规约第 2.0 版。注明表号、发布机构、原链接和加工。遵守第三方例外，不暗示官方制作。 |
| 日本底图、地形、运输及贸易旧库 | 图层和统计沿用 atlas.sqlite 中 jp_source、jp_month_source 与发布文件 | 逐表读取原条款。国土交通省 L03-a 2021 土地利用按库中 CC BY 4.0，保留署名、筛选、坐标转换与重分类说明。不能对全部日本资料套用同一许可。 |
| [Eurostat](https://ec.europa.eu/eurostat/help/copyright-notice)、[世界银行](https://datacatalog.worldbank.org/public-licenses) | 政府职能支出、WDI 国家指标及分类 | 已核对一般再利用条件。Eurostat 保留来源及版本，特别审查第三方、非 EU/EFTA/入盟与候选范围的数据及贸易例外。世界银行自编开放数据通常按 CC BY 4.0 及附加条款，其他机构贡献的指标逐项检查。 |
| [NOAA ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model) | 重采样陆地高程与掩膜 | 沿用 NOAA 公开数据声明和 Natural Earth 署名，保留分辨率及处理说明，独立复查上游数据例外。 |
| [WorldPop R2025A 分区产品](https://hub.worldpop.org/geodata/summary?id=77823) | 项目范围汇总格网、日本精细格网 | 已核对产品页列明 CC BY 4.0 及特定上游衍生库 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/)。按[人口说明](MAP_POPULATION_V12.md)保留 Bondarenko 等、WorldPop、南安普敦大学、2025、[分区 DOI](https://doi.org/10.5258/SOTON/WP00840)、资助和变更。按 ODbL 保守处理衍生数据库、提供机器可读格网和转换代码，未获得各分区派生链的书面确认。 |

另有 [NASA Earth Observatory · Black Marble 2016 Grayscale](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps/)，按 [NASA Earth Science 使用说明](https://science.nasa.gov/earth/faq/)保留 NASA 署名并检查特定版权标记。经纬志提取相同 RGB 通道的灰度值，按 Natural Earth 底图和像元中心掩膜。该离线影像与 GIBS 在线服务分开。原 TIFF 的 SHA256 为 `35fd04c07eb69605e037ecca8f7ce43442a4a109bcac3a84df713661455c1ec8`。

## 短事实与受限资料

- 国家军事概况采用上表 Eurostat。固定设施和使用关系沿用 [CRS 历史报告](https://www.congress.gov/crs_external_products/R/PDF/R48123/R48123.1.pdf)自编表事实以及各国目录出处。成员、观察员和伙伴等按[关系审核记录](MAP_DATA_SOURCES.md)及各 relation_sources 逐项追溯。原网站文字、图像、标志和第三方附图均未取得概括性授权。
- 国防工业企业和生产场所采用[企业网站条款](https://www.lockheedmartin.com/en-us/contact/disclaimer.html)下单独整理的短事实。拟议公告依据[美国政府出版局版权声明](https://www.govinfo.gov/about/policies#copyright)处理美国政府自编事实。保留拟议和历史限定。原件边界见[专项记录](MAP_MILITARY_SOURCES.md)。机构标签依[院校名录](https://scaliseforms.house.gov/constituent-services/faqs.htm)与[联储地区结构](https://www.stlouisfed.org/in-plain-english/the-feds-regional-structure)核对名称，采用 facts_only。该标识描述摘录方式，不授予原页复制权。
- 研究目录、受限 SIPRI 原始材料、原始网页、未经许可的第三方图像和各专题未采用的原件不因本报告而获准入包。历史引用与事实摘录仍需逐项复审。没有实物证据的转载授权一律保留未核准。

## 应用与网络资源

本站 LICENSE 的 MIT 声明适用于对应代码。原样保留 BABEL-LICENSE.txt、D3-LICENSE.txt、THREE-LICENSE.txt、UNICODE-LICENSE.txt 等随附声明。向外提供前还应比对最终清单、第三方字体与附加渲染资源。线上增强的使用条件与离线数据许可分开，见[多视图说明](MAP_VIEWS_V12.md)。[OpenStreetMap 瓦片政策](https://operations.osmfoundation.org/policies/tiles/)不授权批量离线下载。[NASA GIBS](https://nasa-gibs.github.io/gibs-api-docs/#data-use-guidance-and-acknowledgements)保留服务致谢及具体产品说明。自备模板单独核准，令牌不入包。

发行复审需指定拟发布文件和地区、目的与方式，按哈希冻结版本，检查逐项例外、署名可见性、衍生共享方式与原件排除。任何许可、用途或来源版本变化后重做差异核验。未执行部署。

