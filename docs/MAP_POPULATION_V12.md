# v12 全球人口格网

## 资料与许可矩阵

| 项目 | 核验依据及处理 |
| --- | --- |
| 全球项目范围 | 2026-12-14 取得 [WorldPop 分区目录](https://hub.worldpop.org/rest/data/pop/G2_CN_POP_R25A_1km)，SHA256 为 670ff71bae866debe6c35798ee10362e906c1e697e0542576fb13d88bb28ea81。2025 年 242 个记录中按项目排除 CHN、HKG、MAC、TWN，余下 238 份全数采用。目录 KOS 对应下载码 XKX。不新增国家实体。每份原件的记录 ID、URL、SHA256、字节数、有效像元数和人口合计见 data/curated/map-population.json 的 sources 以及 map-raster-index.js 的 population-world。未使用下载中断的全球整包。 |
| 产品与署名 | Bondarenko 等，2025，WorldPop，University of Southampton，Global Demographic Data Project，资助 INV-045237。[分区 DOI 10.5258/SOTON/WP00840](https://doi.org/10.5258/SOTON/WP00840)，R2025A v1，UN-adjusted constrained，30 角秒人数，Alpha 模型估计。[日本记录 77823](https://hub.worldpop.org/geodata/summary?id=77823) 和[美国记录 79855](https://hub.worldpop.org/geodata/summary?id=79855) 均使用分区 DOI。此前资料标注的 WP00845 对应全球整包。 |
| 上游及分发 | [产品页](https://hub.worldpop.org/geodata/summary?id=77823) 列明 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 署名条款和特定上游衍生数据的 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) 条款。[R2025A 发布说明第 5 页](https://data.worldpop.org/repo/prj/Global_2015_2030/R2025A/doc/Global2_Release_Statement_R2025A_v1.pdf) 说明定居区模型采用 Microsoft Building Footprints、Google Open Buildings 和 GHSL 等。按保守口径，人口衍生数据库保留上述署名、改动说明、许可链接并按 ODbL 1.0 共享，连同可机器读取的衍生格网及转换代码提供。人口数据独立于应用代码。没有获得发布方对每个分区具体派生链的单独确认。本次验证仅限本地，无公网部署。 |
| 日本精细版 | 仍使用站点 jp_population_grid.tif。分区下载 SHA256 为 0e6e4155c86d5e87f61a837ad3bd90f993dd19b7a34c475f7a05cb36d6338e3d，和此前证据相同。站点重压缩 TIFF 按有效像元数和逐格人口核对。与全球分区适用同一署名和许可处理。 |

人口估计仅供区域研究，避免个体追踪、歧视和伤害。原件在本地证据目录保留。该模型覆盖北纬 84° 至南纬 60°，上游未建模范围见发布说明表 1。未进行独立地面调查或实测校准。

## 如何使用

首页选择“人口与城市”，放大到 256× 后查看每格估计人数。日本显示 30 角秒明细，其他范围为 15 角分。地图叠加时先扣除汇总格中的日本贡献，再绘制日本明细，保留同格其他分区。颜色按每格人数划分，格子面积随纬度和分辨率变化，不能用颜色直接比较人口密度。

在设施空间查询中应用选区，进入“离线栅格选区统计”选择“全球模型人口（项目范围）”或“日本模型人口”。全球结果已包含日本，二者不能相加。生产分区按原始像元中心所在的全球行列对齐，30 × 30 个原像元组成一格。只加总有效人数并保留原始有效像元数。有效零值保留，无有效像元为 null。选区使用汇总格中心，边界格整格纳入或排除，小范围可能不含任何中心。海洋与掩膜空白不补零，不外推。不同分区边界共享一个汇总格时按实际来源贡献相加，不把全格归属任一国家。

## 复现与验收

在仓库根目录，使用安装了 NumPy、Rasterio 与 Playwright 的 Python。网络采集与离线构建分离。原件目录按 sources 键命名为三字母代码加 .tif，catalog.json 保存上述 REST 响应。输出须为新文件。

```powershell
$p = "D:/map-platform-work/v12/pop"
python -X utf8 -m src.jingweizhi.geography.map_population "$p/catalog.json" "$p/countries" "$p/replay.json"
Get-FileHash "$p/replay.json",data/curated/map-population.json
python -X utf8 -m unittest tests.unit.test_map_population -v
node --test tests/map-population.test.cjs tests/map-raster.test.cjs
python -X utf8 tests/integration/map_population_browser.py "$p/site"
```

- 238 份原件共 358,893,263 字节。汇总文件 5,361,511 字节，SHA256 为 0ada9d668fa6d2157524b8973a5874dc47ed01237dd9cbcd305a0cb3106ef919。正式 integrate 从锁定 JSON 生成 60 个分片共 8,371,083 字节，assemble 从快照索引复用。回退使用独立 v11 快照和配套前端。
- 全量核对 47,043,523 个有效原像元。1,440 × 576 格中 170,108 格有效，可定位比例 100%，其中 84 格为有效零，659,332 格缺失。项目范围总计 6,747,936,648.486195 人，仅为求和核验保留小数。独立脚本 D:/map-platform-work/v12/pop/independent.py 用原始中心经纬度和 bincount 重新分组，逐来源校验哈希，全部有效格及贡献数一致。该脚本与原件留在本地，正式源码提供转换器和全分片回读测试。
- 复制 v11 站点后重建栅格并复制当前 web 资源。原 276 张高程和 630 张日本分片逐字节不变。两项 Python 单元测试、两项新增 Node 测试及原栅格算法测试通过。HTTP 与断网 file:// 各验证东京、纽约、尼泊尔、跨日期线斐济、排除区与海洋六组查询，并验证首尔视窗加载世界格网。以上为专项测试，最终集成、设备和解压复验见总报告。
