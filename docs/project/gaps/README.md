# 2026 优先的年度数据缺口清单

> **2026-12-19 补数后更新：** 本页表格和 CSV 是补数前的基准账本，保留用于对照。第一轮全矩阵补数见 [补数报告](gapfill-20261219/REPORT.md)（62.28% → 59.36%，原 20% 目标未达到）；负责人授权的新口径见 [口径重评估](applicable-20261219/REPORT.md)（首轮 9.05%）；二轮在新口径下冻结 137,524 格并补至 **0.1542%**（去掉自建面板模型层仍为 4.8922%），见 [新口径二轮补数报告](gapfill2-20261219/REPORT.md)。

更新：2026-12-19。范围：`dist/jingweizhi-20261217/site` 的正式八领域数据，249 个实体 × 206 项指标。此页逐项说明缺什么、缺多少、可以先去哪里找；**没有新增或改写任何观测，也没有改变许可、来源或验收记录。**

## 先回答：缺口真的有这么多吗？

按“实体 × 指标 × 年份”的单元格计，确实很多；但这不是几十万个彼此独立的待办。当前正式矩阵只包含 2021–2025 年：五年共 256,470 个格，116,088 个有值，140,382 个缺失（54.7%）。单看 2025 年就是此前报告的 38,534 个缺失。
把最要紧的 2026 年也按同一矩阵列出来，它现在 **0/51,294** 个有值：整个年份不在当前年度窗口里。六个年份合计 307,764 个格，116,088 个有值，191,676 个缺失（62.3%）。按“指标-年”收拢，是 1,236 行，其中 789 行有任意数据，447 行完全无数据（2026 的 206 行全部属于后者）。

这里的“有值”是原始矩阵中的数值记录；另有 12 个有值观测（2021–2024 年各 3 个）因脚注含预测/推算口径被排除在比较之外，它们不是缺测，也不计入可比值。2025 年没有这类排除记录。

## 先分清两个“2026”

- **2026 年发布/获取的报告批次：已经有了。** 当前 206 项正式指标全部来自 2026 年发布或获取的来源版本，例如 WDI 2026-11-16、USGS MCS February 2026、Eurostat/Ember 2026-12-14、UIS 2026-11-24。
- **2026 年的观测值：当前一项也没有。** 生成器只接受 2021–2025 年（`src/jingweizhi/indicators/build.py` 的年份校验写死为 2021 至 2025）；本地 WDI 原件年份列到 2025，Ember 原件 Year 最高到 2025。2026 年发布的报告主要装的是 2025 年或更早的年度观测，不能改标成 2026 年。
- 因此：如果你说的“2026 年报告”是**发布批次**，它已经是当前数据基础；如果指**2026 年观测报告**，目前是空档，需要先扩展年度窗口并取得真实的 2026 年年度值。

## 所有年份（2026 在最前）

| 年份 | 有值单元格 | 缺失单元格 | 缺失率 | 有任意观测的指标 | 详情 |
| --- | ---: | ---: | ---: | ---: | --- |
| 2026 | 0 / 51,294 | 51,294 | 100.0% | 0/206 | [2026 年逐项清单](2026.md) |
| 2025 | 12,760 / 51,294 | 38,534 | 75.1% | 133/206 | [2025 年逐项清单](2025.md) |
| 2024 | 23,863 / 51,294 | 27,431 | 53.5% | 172/206 | [2024 年逐项清单](2024.md) |
| 2023 | 25,215 / 51,294 | 26,079 | 50.8% | 155/206 | [2023 年逐项清单](2023.md) |
| 2022 | 26,702 / 51,294 | 24,592 | 47.9% | 162/206 | [2022 年逐项清单](2022.md) |
| 2021 | 27,548 / 51,294 | 23,746 | 46.3% | 167/206 | [2021 年逐项清单](2021.md) |

当前数据模型没有 2020 年及更早的年度缺口矩阵，因此这里不估计那些年份；若要纳入历史年份，需要先定义单独的历史范围和可比口径。

## 2026 年的来源分布

2026 年缺的是全部 206 项；当前每项都已有不同的主要查找入口：

| 主要来源 | 指标数 | 当前发布/获取批次线索 | 首选官方入口（详见逐项表） |
| --- | ---: | --- | --- |
| WDI / 世界银行 | 132 | 2026-11-16 | [WDI_CSV.zip](<https://databank.worldbank.org/data/download/WDI_CSV.zip>) |
| USGS | 37 | MCS February 2026 | [USGS MCS 2026](<https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf>) |
| EIA | 14 | 2026-12-14 获取 | [EIA INTL.zip](<https://www.eia.gov/opendata/bulk/INTL.zip>) |
| Ember | 8 | 2026-12-14 快照 | [Ember 年度发电量](<https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv>) |
| Eurostat | 7 | 2026-10 至 2026-12 | 逐指标变化的数据集 API；见逐项表 |
| ITF / OECD | 7 | 2026-12-13 取数 | [OECD/ITF Trends SDMX](<https://sdmx.oecd.org/public/rest/v1/data/OECD.ITF,DSD_TRENDS@DF_TRENDS,1.0/.?startPeriod=2021&endPeriod=2025&format=csvfilewithlabels>) |
| UNESCO UIS | 1 | 2026-11-24 | [UIS API](<https://api.uis.unesco.org/api/public/data/indicators?indicator=EXPGDP.TOT&geoUnitType=NATIONAL&start=2021&end=2025&footnotes=true&indicatorMetadata=true>) |

2026 年的逐项清单见 [2026.md](2026.md)，其中每一行都写明当前来源、是否有 2026 年观测（当前均为 0/249）和官方入口。不要把 2025 年值顺延为 2026 年值；WDI、Ember 等多数年度数据在 2026 年末尚无 2026 年全年值。

## 六个尚未进入正式 206 项的名称级缺口

它们没有稳定指标 ID，所以不在上面的年度单元格数里；是“候选/待补充”，不是已确定可取的正式序列。

| 缺什么 | 当前状态 | 可能从哪里找 |
| --- | --- | --- |
| 粗钢产量 | 正式八领域未列入；本地已有 worldsteel 年度资料及候选研究，尚未接入 | worldsteel *World Steel in Figures* 年度国别表（2026 版含 2024、2025，主要产钢国前 50）；BGS WMS 可作交叉核对。本地线索：`research/world-steel/steel.py`。 |
| 机动车产量 | 正式八领域未列入；现有 OICA 年度表候选 | OICA [Production Statistics](https://oica.net/production-statistics/) 的国别年度表（当前本地 `prod-total-2025.pdf` 覆盖 2019、2021–2025，约 43 个生产国，不是 249 实体全覆盖）；UNIDO 工业统计可作补充线索。本地：`research/world-cars/extract.py`。 |
| 研发支出总额 | 正式八领域未列入；现有 UIS 购买力平价/现价候选研究 | UNESCO UIS 研发支出（GERD）系列，API 的 `EXPPPP.CONST` / `EXPPPP.CUR`；OECD 成员国 ANBERD 可作补充。本地：`research/world-rd/build.py`。 |
| 现役兵力 | 正式八领域未列入；候选 `MS.MIL.TOTL.P1` 被保留为待补充 | 世界银行 WDI 的 `MS.MIL.TOTL.P1`（来源标注为 IISS *The Military Balance*，年度序列）；同时查 IISS 原表和年份，不能用旧年兵力补 2026。本地：`research/world-sources` 与 WDI 原件。 |
| 主要装备分类汇总 | 正式八领域没有可比的全球总量；地图只列部分公开设施/关系 | SIPRI Arms Transfers Database（转移流量，不是存量）、UNROCA 官方转让报告、IISS *The Military Balance*（按国家与类别的库存，需原表核对）分别建项；没有单一开放来源可直接给全球汇总。 |
| 道路总里程 | 已有 `ITF.INFRASTRUCTURE.KM.ROAD.ROAD` 的局部覆盖；统一的全球总里程仍缺 | ITF/OECD Trends 的 `ITF.INFRASTRUCTURE.KM.ROAD.ROAD` 先补齐年度与国家；再查 UNECE/各国交通统计和 Eurostat 道路长度。不要与“公路网长度”局部样本或分道路类型直接相加而不核对口径。 |

## 可以复用的已有研究线索（不是自动批准的数据）

- [`research/p11-lead/inputs.json`](../../../research/p11-lead/inputs.json) 记录了 2025 年缺口研究的 OECD 国民账户、Eurostat `demo_gind`、OWID 能源/人口密度等来源；该批仅覆盖 2025 年，不能直接拿来填其他年份。
- [`research/p11-lead/README.md`](../../../research/p11-lead/README.md) 说明 2025 年 380 项候选序列和 20 个重点国家的缺口；它保留原表、计算列和相关口径的区别，不能把“可查资料”当作已采用。
- [`research/world-expansion/README.md`](../../../research/world-expansion/README.md) 是 380 项扩展研究版的复核入口，含粗钢、机动车、研发总额等候选；研究版不是正式配置或正式 206 项。
- 本地原始资料先查 `research/domain-collect/` 对应领域；正式八领域现已采用的来源列在每个年度逐项表的“来源”列。

## 怎么使用

- 要查 2026：先读 [2026.md](2026.md)；206 项全缺，按来源分组去确认是否已发布正式年度值。
- 要查某年的全部 206 项：直接读对应的年度清单；每行都有“缺什么”和“可能从哪里找”。
- 要筛选/排序/二次处理：用 [gap-ledger.csv](gap-ledger.csv)（1,236 行，UTF-8 BOM）和 [gap-by-domain-year.csv](gap-by-domain-year.csv)（48 行）；机器可读的年度汇总见 [year-summary.csv](year-summary.csv)。
- 本清单只处理八领域年度指标；地图、目录、遥感和部署等专项另有记录。许可审核记录保持原样；按负责人 2026-12-19 的决定，它不再是本轮继续找缺口的阻塞项。
