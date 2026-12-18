# 地图来源及发行排除复核 · v13

本地研究候选保留原有数据。没有独立核准的发行批次。沿用 [v12 的提供方、署名与加工说明](MAP_LICENSE_V12.md)。本次核对本地字节和登记内容，未重新访问上游或判断特定法域下的许可效力。查到文件、公开可访问、公开领域标记、事实摘录和已核准发行是不同状态。

## 复验

在完整源码工作树根目录运行。先为待验站生成新库存。如果已有同版库存可复用。所有输出都应在站点之外的新目录。示例证据路径仅适用于本机，复验新增来源时向 `$roots` 追加原件目录或文件。每个目录仅扫描直接子文件。无原件可省略对应参数，报告记为未匹配。显式指定无效路径会报错。

```powershell
$site = 'D:/map-platform-work/v13/delivery/site'
$batch = 'D:/map-platform-work/v13/rights/' + [guid]::NewGuid().ToString('N')
python -X utf8 manage.py map-inventory --site $site --output "$batch/inventory"
$roots = @(
  "evidence"
  "evidence/sources"
  "evidence/jp"
  "D:/map-platform-work/v12/data"
  "D:/map-platform-work/v12/domains"
  "D:/map-platform-work/v12/lights"
  "D:/map-platform-work/v12/pop/countries"
  "D:/map-platform-work/v13/topics"
  "D:/map-platform-work/v13/identity"
  "data/curated"
  "research/expansion"
  "research/expansion/port_coordinates"
  "research/round5/military-agent"
  "research/round6/military-agent/raw"
  "research/round6/relations-science-agent/raw"
  "work/map-platform-final-v11/country_map.geojson"
  "work/map-platform-final-v11/districts.geojson"
  "work/map-platform-final-v11/rail_by_area.geojson"
  "D:/map-platform-work/geonames-countryInfo.txt"
  "research/round5/au.raw"
  "research/round6/ror.raw"
  "research/expansion/x-leads/crs.pdf"
  "work/dsca-25-08-federal-register.html"
  "work/lockheed-virtual-site-tours.html"
  "work/map-platform-final-v11/world_elevation.tif"
  "work/map-platform-final-v11/jp_population_grid.tif"
)
$proof = foreach ($item in $roots) { '--evidence'; $item }
python -X utf8 src/jingweizhi/geography/map_rights.py --site $site --inventory "$batch/inventory" --output "$batch/audit" @proof
python -X utf8 src/jingweizhi/geography/map_rights.py --site $site --inventory "$batch/inventory" --output "$batch/gate" @proof --require-release
python -X utf8 -m unittest tests.unit.test_rights_v13 tests.unit.test_map_inventory
```

普通命令成功只表示复核完成。强制发行检查应返回 1，保留报告并显示 Distribution blocked。库存或哈希链不一致属于复核失败，不能将任意非零退出当作有效拒绝。脚本重放站点库存，与输入 JSON 全量比较，不执行站点脚本。它不复制原件、不生成发行包、不修改现有研究包，也不替代独立部署流程。

## 全球指标原件复核

单独复核全球指标时，在上面命令中只保留 `--evidence evidence/sources` 即可，其他类别的匹配数会随证据范围变化。默认读取源码根目录的 `sources.lock.json`，也可用 `--source-lock` 指定站外独立锁。默认锁缺失时保留未匹配诊断，显式指定不存在的锁会报错。报告记录锁文件 SHA256。不要从候选站导入锁或原件。

- `summary.json` 中的 `evidence.metrics` 仅统计库存指标行的直接摘要匹配。v13 预期为 0/246。`metric_links.matched` 另按指标 ID 关联数据库 source 表，核对来源 URL、抓取时间、摘要及国际数据回执，已有直接摘要须一致。预期 WDI 201 项、ITF 24 项、Eurostat 21 项，共 246 项。两组计数不可相加。
- `metric_links.verified_originals` 按登记文件名去重，预期 12 份。每份要在指定证据中找到唯一同名文件，核对字节数、实算 SHA256 和同目录 .meta 回执全文。多个指标可以共用一份原件。来源 ID 或锁路径重复会中止审计。
- 在 `sources.json` 筛选 `kind=metrics`，以 `key` 定位指标。`original` 并列来源、回执、实算摘要与失败列表。缺 ID 查 linked_id，缺锁登记查 locked_file，缺件查 original_present，字节不符查 original_sha256，回执不符查 sidecar。汇总 failures 按失败检查计数，同一行可能有多项失败。
- `doc_url` 和 `license_url` 分别登记文档与条款链接，汇总 document_urls、terms_urls 仅表示有链接。原件匹配不验证文档内容、条款效力、指标提取正确性或发行许可。任何关联结果均不改变直接证据缺项、独立核准或发行门禁。

## 读表

- `summary.json` 记录站点清单与库存文件 SHA256、分层数量、许可声明文件、逐类证据匹配数和发行决定。研究数量等于独立核准加排除数量。仅计数条目单列。关系按来源登记分组，包含零条关系的登记。栅格以数据集计数。
- `sources.json` 按 kind、key 定位来源，记录登记字段、缺项、证据摘要、缺失分件、决策原因。对象按图层和来源分组，完整明细与多页摘要回查原 inventory.json。附加证据按元数据去重，含港口分页、国家尺度分类、身份合并及重定向。不同种类的来源行数不能相加充当对象数。库表按表、序号、实体与 ID 定位。指标保留条款链接，指标行本身没有原件摘要。
- `matched` 表示指定文件集合中有字节相符的输入。航道多页取按文件名排序的各页十六进制摘要串再算 SHA256。港口按偏移顺序拼接原始响应再算 SHA256，项目元数据单列。格网输入包含既有快照和加工文件，世界人口分区和夜光原图另列。匹配不能证明上游来源真实性、加工无误、条款仍有效或第三方权利已解决。
- `review_candidates` 仅为建议优先复审的批次。依 [v12 的 Natural Earth 记录](MAP_LICENSE_V12.md) 选用城区、河流、湖泊三层。每项锁定对象来源元数据、矢量登记和按摘要排序的整层分片摘要列表，三者作为数组按键排序、无多余空白、UTF-8 编码后算 SHA256。缺原件、元数据或成品变更即退出该名单。更新时应复读条款、核对底图裁切、署名和全部派生字段，再人工更新指纹。来源名或许可关键词不会自动扩展名单。
- `cleared` 仅承认绑定站点清单、来源键及批次指纹的独立核准记录。当前集合为空。未知和新增来源默认排除。整站仍缺文件级核准机制，混合分片、辅助证据、历史数据库、第三方代码、字体和网络服务均需另审。当前 `release_allowed=false`、`release_files=[]`，无任何可直接发布的文件。上线前必须另行完成整站审查并落实部署授权。

## 回放基准

2026-12-15 在 v12 终站（清单 SHA256 为 `69a62dfb34cfb278762c72e3724f7102fe7a229a2b2e4eb450df95abfc766157`）执行上述范围的普通审计。本地 `D:/map-platform-work/v13/rights/audit3` 的研究数量为对象 257,280、关系 799、栅格 4。13,773 个对象进入优先复审范围，三类独立核准均为 0。对象来源 78/78、关系来源 23/23、栅格 4/4、格网附加输入 239/239、矢量输入 8/8、标签 2/2、辅助证据 53/53 均有匹配。旧数据库来源匹配 3,269/4,834，余 1,565 行未匹配。246 个指标行没有可独立核对的原件摘要。以上分母均为登记行或数据集，不代表完整授权，也不代替 v13 新站的重新核验。
