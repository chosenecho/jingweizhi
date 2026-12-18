# 经济领域整理结果

## 资产清点

475 个资产的逐项记录在 economy-assets.jsonl。按目录分组，trade 361，finance 42，imf 28，income 17，unsd 14，unctad 10，worldbank 2，根清单 1。记录分别列出完整性、解析检查与许可核实深度。现有解析器的 imported 状态不能单独证明分隔符、编码或统计语义正确。除 WDI 外，本轮未重新计算所有原件哈希，记录使用 quality-v1 的哈希快照，并明确标注。

## WDI 独立下载

正式输入为 data/curated/pilot-wdi-gdp-consumption.json。输出接口为 src.jingweizhi.sources.wdi_release.build(output, source=INPUT)，输出 pilot-wdi-gdp-consumption.csv，返回数据行数。无需本地原件即可构建，原件逐值验证单独在测试中执行。

采用 NY.GDP.MKTP.KD 和 NE.CON.PRVT.ZS。前者为 GDP，2015 年不变美元。后者为家庭及为家庭服务的非营利机构最终消费支出占 GDP 比重，家庭消费口径包括自有住房估算租金，并不等于全部最终消费。保留 WDISeries.csv 的完整定义、统计方法、限制和原始来源。两项均为年度国民账户统计，可含官方估算和后续修订，不能统称最终实测。

原件为 research/domain-collect/economy/worldbank/WDI_CSV.zip，SHA256 为 abbe23673c4e33387e8a7bd02fe31ca26fff841377fa5ce855c18094b1ec52af。两项系列元数据均明确 CC BY-4.0，CSV 携带署名、许可 URL、源哈希及修改说明。

实体使用 src/jingweizhi/indicators/build.py 的 COUNTRIES 比较集合，共 194 个。enrolled() 的 48 个代码用于国家专题，经主控核对后本下载采用比较集合。VAT 在原件无行，在输入 absent_source_entities 中单独声明，不伪造空值行。PRK 保留源表空单元格。排除 CHN、HKG、MAC、TWN 和汇总实体。

覆盖 1960 至 2025 年，386 个实体指标宽行，25,476 个年度 CSV 行，其中 19,006 有值，6,470 为空。空值标 source_empty，禁止补零、前向填充或替换估算。未改动比较指标配置、排名或已有数据。资料页注册与 integrate 由主控完成，本模块不部署。

验证命令为 python -X utf8 -m unittest tests.unit.test_wdi_release -v。两项测试覆盖原 ZIP SHA256、系列许可和元数据、全部值和空值、下载字段、实体及重复记录等错误输入拒绝。

## WID 解析更正

独立数据库为 work/wid-corrected.duckdb。wid-parse-corrections.json 记录成员 SHA256、表名、表头、严格 CSV 参数和全部行宽及单元格比较。CA、DD、FR 的现有解析表头误把分号内容并入一列。GB 原表头正常，也按请求重读核对。四表分别 1896、194、2186、2102 行，共 6378 行，每表 18 列。全部使用 UTF-8-SIG、分号分隔和双引号转义。未改原 ZIP、quality-v1 或原库。主控合并 quality-v2 时应以该独立库更换四表并更新目录表头、字段信息及记录。

## 其余限制

WDI 其他系列必须逐项查许可，包内包含 SIPRI 限制系列，不能把整个 ZIP 概括为全部可采用。IDS 大多数系列许可字段为空，2026 年以后债务数值也需明确预计偿债等统计性质。IMF 数据商业再利用条件及预测年份边界待逐项复核。UNCTAD 汇率来源许可目前仍依赖清单记载，须复核该数据集正式元数据。贸易、金融及收入组内大量资料仍属于清单许可声明和解析库存层次，未新增采用。已有 ICT 贸易试点保留其独立核实结论。本轮不会因目录出现 imported 或许可宣称而自动批量公开。

## 运行记录

2026-12-16 本地整理。guard 曾因 SQLite 被锁报错，后续登记成功。实际模型运行证据不可确认，effective 保持 null。无发布操作。
