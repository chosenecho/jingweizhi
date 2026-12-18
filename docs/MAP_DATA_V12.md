# v12 线面、来源与实体复核

本页记录以 v11 为基础的对象生成器单独试构建。验收目录为 D:/map-platform-work/v12/data/test，仅用于数据对照。最终站点的浏览器性能、全套打包和公开发行许可另验。

## 数据变化

| 批次 | 可查询对象 | 数量 | 涉及实体 | 版本、口径与局限 |
| --- | --- | ---: | ---: | --- |
| A | 铁路区段 | 23,425 | 141 | v11 rail_by_area 全部区段。按原图来源行和国家裁切后的段编号，不能当作线路数、车次或总营业里程 |
| A | 行政区 | 4,500 | 247 | v11 districts 中除单一南极轮廓外的分区。个别地区仅有整体几何。原底图和实体不变 |
| A | 城区 | 10,745 | 187 | Natural Earth 10m v4.1.0 概略建成区。无城市名时保留来源编号，不按邻近关系赋名 |
| A | 河流 | 1,725 | 145 | Natural Earth 10m v5.0.0 水系，保留湖泊中心线、运河、间歇河流等原类型，不推断通航 |
| A | 湖泊 | 1,303 | 98 | Natural Earth 10m v5.0.0，含水库和碱湖。岸线受概化和底图裁切影响 |
| B | 工业区 | 679 | 1 | 纽约市城市规划局 202609 版 nyzd 层全部以 M1-、M2-、M3- 开头的分区，含混合居住用途，保留 ZONEDIST。仅为规划用途，不能据此认定在产企业 |
| B | 能源产区 | 50 | 1 | U.S. Energy Information Administration，ShalePlays_US_EIA_Dec2021，全部 50 个致密油、页岩气地质区。保留盆地、岩性和参考资料，面可重叠。无开采量、在产或储量结论 |

表中新增 42,427 个对象均有几何。现有工业区 2 条和能源产区 1 条无 ID 补充计数继续独立保留。图层按 WGS84 经度、纬度交换。Natural Earth 日期未核实，date 保留 null。版本、获取日期和来源日期分开记录。城区、河湖按 v11 country_map 面裁切，每个国家和原要素至多生成一个有实际面积或长度的对象。边界以原项目实体范围为准，海岸外和既有范围之外的部分不计。跨国同源要素可对应多个分区对象。概化后的相邻面可能有局部空隙或重叠，避免用这些轮廓替代原有统计分区。

[Built with Natural Earth，公有领域](https://www.naturalearthdata.com/about/terms-of-use/)。[纽约市原件说明](https://data.cityofnewyork.us/City-Government/Zoning-GIS-Data-Geodatabase/mm69-vrje)与[开放数据条款](https://www.nyc.gov/opendata/get-started/FAQs)。[EIA 原件入口](https://www.eia.gov/maps/oil-naturalgas.php)与[再利用说明](https://www.eia.gov/about/copyrights_reuse.php)。EIA 下载包内元数据列有 public use，署名保留 EIA、Enverus DrillingInfo Inc. 和 USGS。仅采用 EIA 所制地质区派生轮廓，未转发任何原始钻井数据。未采用非商用日本工业用地或许可不明确的候选资料。生产来源 URL、许可、原件哈希、章次和显示级别见 config/map-layers.json。当前范围没有补齐各国工业区和能源生产情况。农业、航道、矿产、金融、数字通信、环境和军事等缺口沿用原计划单独登记。本次未增补军事位置。

## 证据与迁移

仅对同一国家、同类的 ROR 与官方科研组织名录做同名候选生成。已复核 30 对，17 对美国能源部和 11 对 Helmholtz 的官网域名匹配，保留 ROR 主 ID、原位置精度和官方记录全文字段及出处。GFZ 与 Helmholtz Munich 的两方域名不一致，标作 pending，双方均保留。官方名录详情页仅存摘要哈希、链接、日期和核对所需域名，不分发网页。旧目录和 ID 不变。该方法未解决跨语言异名、联合运营或所有同址设施问题。

生产索引 version=2。aliases 将被归并的旧 ID 映射到当前 ID。properties.identity_evidence 保留决策、来源和第二条记录。sources[source_id].defaults 只补回具有 coordinate_provenance 键的目录对象的 license、source_sha256、source_note、retrieved。城市虽也使用 ROR，字段口径独立。Python 解码见 map_vectors.restore_row。旧版默认空状态和空观测数组仍按原规则恢复。新分片 key 和文件名带规范对象数组 SHA256 前 20 位，分片索引另列实际文件的完整 SHA256。cacheVersion 是加入自身前整个紧凑索引的 SHA256。更换版本应重载索引并清空已解码对象缓存。旧物理文件不参与新清单，回退可直接使用原 v11 独立目录。

有 geometry 时，coordinates 仅为展示锚点。完整轮廓和 bounds 用于空间查询，跨日界多部件保守扩展经向至全球。无 geometry 时沿用旧点或无坐标语义。所有生产面经 GEOS 验证，THR001 原件修复后残留的退化线未纳入面。经度跨度达到 180 度的单部件、触极、不闭合、无效拓扑和来源许可变化均阻断构建。ID 采用来源键及当前正式快照内的原始标识。缺少长期主键的 FID、原行号及段号随上游换版可能重排，换版前必须复核并迁移旧链接。

## 离线重放

从项目根目录使用 Windows Python 3.12，常规构建的几何校验依赖 Shapely，原件采纳另外使用 .deps 的 pyogrio 与 pyproj。自有模板、分类和人工决策随源码保存。下面两个模块仅用于原件复核，日常 integrate 不需要访问外部原件。原始目录为 D:/map-platform-work/v12/data，包含 urban、rivers、lakes 三个 Natural Earth ZIP，plays.zip、nyc.zip 和以 13 个 ROR 编号命名的 Helmholtz 官方中心详情 HTML。纽约市原始下载路径为 [地理数据库](https://data.cityofnewyork.us/download/mm69-vrje/application%2Fx-zip-compressed)。科研证据另读 research/round6/ror.raw 与 research/round6/relations-science-agent/raw 下的 doe、helm。基础站点提供已验证的 directory-data.js、atlas.sqlite、country_map.geojson、rail_by_area.geojson 和 districts.geojson。此复验依赖既有快照，未证明从零重建全部底图。

~~~powershell
$d = 'D:/map-platform-work/v12/data'
$b = 'work/map-platform-final-v11'
$out = Join-Path $d ([guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $out
python -X utf8 -m src.jingweizhi.geography.map_adopt_vectors $b $d "$out/vectors.json"
python -X utf8 -m src.jingweizhi.geography.map_review_evidence $b $d "$out/identities.json"
Get-FileHash "$out/*.json",data/curated/map-identities.json,data/curated/map-vectors.json
python -X utf8 -m unittest tests.unit.test_map_data_v12 tests.unit.test_map_platform tests.unit.test_map_relations tests.unit.test_map_integration -q
~~~

两份逐字节重放结果与正式输入相同。map-vectors.json 的 SHA256 为 92d163f9d82c829545d1ca7e461de70698bc13eefd0aa2b0b25116eaef2a1a43，map-identities.json 为 c338ef5a74c30a88fc5333c577610ac7f3ce8ea218b579459bd681fd7ae45e85。针对性测试 22 项通过。

独立试构建生成 2,159 个分片，连同索引为 214.32 MiB。242,251 条记录减去 28 条归并和 35 条仅计数项后有 242,188 个可查对象，240,969 个可定位。v11 与试构建分别按分片读取，校验新增分片 SHA256，恢复稀疏字段后排除新增 identity_evidence，逐项核查保留的 199,761 个旧对象，原字段相同。旧 ID 差集等于 aliases 键集合，799 条关系相同。该结果仅针对本页记录的试构建。
