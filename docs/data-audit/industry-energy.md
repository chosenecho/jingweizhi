# 工业、能源、基础设施及剩余领域审查

本次检查日期为 2026-12-16。原件和 quality-v1 数据库未修改，未发布。审查状态按资产记录在 industry-energy-assets.jsonl 和 remaining-assets.jsonl。目录核查仅表示文件、哈希和既有导入记录已查验，不表示许可、来源或统计口径通过。

## 统计范围

industry 327、energy 90、infrastructure 62，共 479 项。另核查 population 42、science 21、military 361、industry_work 6，共 430 项。每项重新计算 SHA-256，与目录比对，保留原采集清单的来源线索。压缩包成员状态来自 quality-v1，未经逐成员统计口径审核。

## Ember 年度试点

本地 release_generation_yearly_global.csv 的 SHA-256 为 130295933e12e7918c64a998b71aef07e7c139d470b1c0f520a937a1767b3f81。选取 Country or economy、Total generation、Is aggregated source=True 和 Generation (TWh)，保留原数值字符串。年度电力产量不同于需求，缺失年份不补零。

既有比较实体 COUNTRIES 为 194 个，国家专题 manage.enrolled 为 48 个。5,267 条国家年度观测，历史覆盖 184/194 和 48/48，2025 年覆盖 91/194 和 48/48。历史无观测的比较实体为 AND、FSM、LIE、MCO、MHL、PLW、SMR、TLS、TUV、VAT。数据不进入排名。

官方年度数据页面为 https://ember-energy.org/data/yearly-electricity-data/ ，下载为 https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv 。年度许可单独核对 https://ember-energy.org/creative-commons/ 。官方页面搜索索引明确声明 Ember content is released under a Creative Commons Attribution Licence (CC-BY-4.0)，可以署名后分享及改编。直接抓取官网返回 403，取证使用官方页面索引内容，全文摘录在 ember-license-evidence.txt。未将第三方年度引用页作为许可证明，也未将此结论套到其他资料或独立上游原件。发布下载保留 Ember 署名、CC 链接、官方条款链接、原件哈希、版本和筛选声明。

运行 python -X utf8 -m unittest tests.unit.test_ember_yearly_release -v，两项测试通过。逐值对照 5,267 条、导出后再读对照，以及错误实体、年份、单位、负数、NaN、缺失、重复、聚合标记和元数据的拒绝测试均通过。integrate 和 library 由主控处理，本任务未改动。

## 其他候选及限制

- WDI 全量包中 IT.NET.USER.ZS 和 NV.IND.MANF.CD 的 WDISeries.csv 明列 CC BY-4.0。前者是过去三个月使用互联网的人口比例，来源 ITU。后者为制造业增加值、现价美元。48 个专题 2024 年分别覆盖 48 和 45 国。许可不扩展到包内所有序列，特别是 IEA 来源需逐序列检查。两指标已在现有配置，先核版本，避免重复建项。官方条款 https://datacatalog.worldbank.org/public-licenses 。
- EIA INTL.zip 法国序列实际使用 geography=FRA，示例年度太阳能等装机容量单位为 million kilowatts。官方复用规则 https://www.eia.gov/about/copyrights_reuse.php 允许使用和分发 EIA 数据，仍须逐序列核来源、单位和版权字段。未接入。
- FAOSTAT 土地利用可参考官方数据库条款 https://www.fao.org/contact-us/terms/db-terms-of-use/en/ ，特定数据集的许可例外、估算标记和国家代码仍待核，未接入。
- USGS MCS2026 官方数据页 https://www.usgs.gov/data/mineral-commodity-summaries-2026-data-release 标明 CC0，DOI 10.5066/P1WKQ63T。本地 CSV 严格 UTF-8 失败，编码、脚注和具体文件身份仍待核。未接入。
- BGS、worldsteel 和 SIPRI 相关资产逐项标 held_license_review，原件保留本地。现有可访问网页、镜像和第三方 CC 声明不足以批准原件再分发。UNIDO、OICA、GlobalFirepower、UNROCA、维基页面和其他未审核源也未获许可通过。

## 编码与格式

encoding-review.jsonl 列出 7 项待确认编码文件，包括 FAOSTAT 机械数据两成员、USGS CSV、LLV 两文件和 WTO 两 ZIP 成员。LLV 的德语字符字节与单字节编码相容，WTO 压缩包未提供明确编码声明。cp1252 可解码无法证明原编码，全部保留未确认。WTO 大文件未重新全量解码，引用既有 UTF-8 失败偏移，未改原件。

binary-review.jsonl 逐项记录 21 个成员的字节数、哈希、文件头和检查结果。8 项 JPEG 检查签名，2 项 ODS 解析 content.xml 并列出表名及物理行数，行重复属性需另行展开。TTL、CPG、PRJ 可严格 UTF-8 解码，属于文本。SHP/SHX 核对 shapefile 文件头，MDB 核对 Jet 签名。Stata、DBF、SBN、SBX 和 FWS 仍有语义解析工作，格式检查不代表许可通过。

## 剩余领域分组

| 领域 | 分组 | 数量 | 本轮状态 |
|---|---|---:|---|
| population | migration-employment | 15 | 逐文件哈希与目录检查，未批准整组许可 |
| population | 根目录资料 | 27 | 逐文件哈希与目录检查，未批准整组许可 |
| science | _docs | 3 | 逐文件哈希与目录检查，未批准整组许可 |
| science | innovation-trade | 11 | 逐文件哈希与目录检查，未批准整组许可 |
| science | 根目录资料 | 7 | 逐文件哈希与目录检查，未批准整组许可 |
| military | defense_industry | 14 | 逐文件哈希与目录检查，未批准整组许可 |
| military | military_bases | 10 | 逐文件哈希与目录检查，未批准整组许可 |
| military | military_economy | 13 | 逐文件哈希与目录检查，未批准整组许可 |
| military | military_equipment | 323 | 逐文件哈希与目录检查，未批准整组许可 |
| military | 根目录资料 | 1 | 逐文件哈希与目录检查，未批准整组许可 |
| industry_work | 采集工作文件 | 6 | 逐文件哈希与目录检查，未批准整组许可 |

WPP 和 UNCTAD 已有正式样本的许可与统计说明由既有专项审核记录承载，本轮 remaining-assets 的 catalog_checked_only 表示本轮未重新批准全部原件。军事资产中的少量 SIPRI 命中文件已另设保留状态。完整逐文件路径、哈希、成员状态及来源线索见配套 JSONL。

## 交付边界

主控 guard 租约覆盖 docs/data-audit，初次登记写入发生冲突。经主控明确协调，子任务仅写 industry-energy.md、industry-energy-assets.jsonl、remaining-assets.jsonl、binary-review.jsonl、encoding-review.jsonl 和 ember-license-evidence.txt，主控只写 README。正式交付文件已放在 docs/data-audit。模块、curated JSON 与测试已登记独立租约。实际运行时模型无法从工具证据确认，guard effective 保持 null。

## 审查状态计数

工业、能源、基础设施 479 项中，452 项仅目录检查，23 项受限或许可待核保留，2 项 USGS 文件因编码问题保留，1 项 Ember 年度完成试点逐值验证，1 项 WDI 包完成两个序列的元数据及覆盖检查。剩余 430 项中，421 项仅目录检查，3 项 SIPRI 相关资产保留，6 项为采集工作文件。909 项许可字段中 880 项未获本轮整件许可批准，26 项受限或待核，2 项 USGS 官方记录 CC0 但编码待核，1 项 Ember 按官方索引声明确认 CC BY 4.0。WDI 只批准所核两个序列的许可，不给整个包盖章。

guard snapshot 后测试实际通过，但 pass 返回 missing or stale snapshot，整工作树并行修改使快照失效。本任务不将 guard 检查标为通过。主控需在最终集成工作树再次运行测试并完成 snapshot/pass/check。
