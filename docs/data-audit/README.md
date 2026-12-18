# 本地资料整理结果

## 当前入口

- 1442 个资产全部重新计算 SHA256，与登记一致，包含根目录的一份补收清单。
- 新质量目录在 evidence/sources/grokbot-domain-20261216/quality-v2/catalog.sqlite。
- asset_audit 保存全量完整性记录，asset_review 保存全部资产的审查说明。完整性通过不代表许可批准。
- table_location 指定每张表所在数据库。85 张更正表在 quality-v2/corrected.duckdb，其余仍在原 data.duckdb。旧库和原件未改写。
- 新图集在 work/domain-organized-build-v1，资料下载入口为 guide.html。没有部署，没有调整既有排名，没有大规模重构数据库。
- 输入锁 config/releases/domain-organized-20261216.json 已设为默认集成输入。

## 解析修正

| 范围 | 表数 | 核对结果 |
| --- | --- | --- |
| FAOSTAT 分隔符 | 3 | 140179 行，全部单元格与原件一致 |
| 世界银行说明行 | 78 | 20704 行，明确第五行表头，说明保存在 wb_preamble |
| WID 元数据 | 4 | 6378 行，分号及双引号严格读取，3 张异常，GB 另行重建复核 |

共 85 表、167261 行，字符串、空值和原行号按各报告保留。目录字段和表位置已经同步。脚本 tools/data_audit.py、tools/merge_data_audit.py、tools/finalize_data_audit.py 依次执行，依赖本地两个 work 修正库及逐表报告，输出须为空的新目录。脚本是本轮可重放工具，尚未设计为通用增量导入器。

## 正式下载

| 数据 | 行数 | 限制 |
| --- | --- | --- |
| Ember 法国月度 | 36 | 原试点，2020–2022 |
| UNCTAD 法国 ICT 贸易 | 36 | 原试点，当前美元百万 |
| WPP 多哥人口 | 151 | 原试点，估计和中方案预测分开，未修订全球汇总 |
| 新 WDI GDP 与消费占比 | 25476 | 19006 数值、6470 源空值，VAT 无源行单列说明 |
| 新永久作物用地占比 | 194 | 2024 年，188 有值，5 源空值，VAT 无源行 |
| 新 Ember 年度总发电量 | 5267 | 历史184实体有值，2025年91实体有值，缺失不补零 |

新增为资料页独立 CSV，保留来源、许可、哈希、范围和修改说明。比较实体沿用194项，国家专题仍为48国，基础地理库249实体另有用途，三者覆盖率分开。Ember 年度许可来自官方页面搜索索引，直接抓取返回403，证据和限制见 ember-license-evidence.txt。

## 全量目录和未完成项

agriculture-review.jsonl 覆盖57项，economy-assets.jsonl 覆盖475项，industry-energy-assets.jsonl 覆盖479项，remaining-assets.jsonl 覆盖其余430项。根补收清单另行登记。报告分别见 agriculture.md、economy.md、industry-energy.md。

多数资产仅完成目录、完整性或重点原件核查，未逐件完成实质许可和统计口径审核。尚未核实的来源没有整体批准。

- encoding-review.jsonl 中7项编码仍待证据。Windows-1252能解码不足以证明正确编码。
- binary-review.jsonl 中21项完成格式核查，部分仅识别签名，3项未解析及1项FWS未知，未全部语义抽取。
- UIS-RD-Database-Background-Information.pdf 是HTML错误页，不能当有效PDF。
- FAOSTAT与WDI阿根廷2024农业用地数值冲突，暂缓采用。
- BGS、worldsteel、SIPRI、UNIDO、OICA等受限或许可未明资料保留本地。
- WDI只采用已核准系列，不能把许可推广至整个包内第三方数据。
- UNCTAD、WPP质量目录过时的试点许可状态已同步至正式JSON，仅适用已核实样本。

## 验证

六模块合计9项单测通过，核对原件、采用值、缺失和非法输入。integrate成功生成4488文件，159个资料下载。manage.py check通过，48国家专题、249基础实体、23GIS图层，2490项独立检查通过。Chromium实际打开离线guide.html，6个下载字节与构建文件一致，无页面脚本错误。本轮没有全站浏览器回归及线上验证。

SQLite integrity_check通过。85张修正表逐单元格复核通过。原工作区大量未提交修改保留，没有Git提交。

并行阶段guard部分快照因工作树变化失效，主控最终在稳定工作树重新执行整体验证。实际运行模型缺少可核对证据，effective保持null，未伪造模型证明。

