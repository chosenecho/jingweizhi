# 新西兰专题

2026 年 12 月 14 日（香港）核对。15 个领域、35 个来源、140 个序列、760 条观测和 3 个历史案例。125 个序列覆盖 2021—2025 年，97 个有完整的 2026 观察期。标为 2026 的年度流量多截至当年 6 月，未用季度或月度值预测 12 月全年。

## 复现和复核

从项目根目录运行，仅需要 Python 3.12 标准库。

~~~powershell
python -B countries/NZL/verify.py
python -B countries/NZL/generate.py
python -B countries/NZL/verify.py
~~~

- sources.json 列出文献、版本、网址、机构、适用的再利用说明。extract 标识直接提取的输入。facts.json 保存其中 27 份文件的 SHA-256 和 131 项整理好的全国指标。另 9 项能源数据与文字核对结果在 generate.py 中。profile.json 汇总所有序列、中文解读、定位和案例。每一期优先采用 refs 里的来源、表位及数据状态，未覆盖的字段沿用所属序列。
- verify.py 离线重建并比对发布快照，验证来源、字段、年份、数值、国别总量和研究结论中的计算。逐季加总的进出口允许相差 2 百万新西兰元，初级产业出口允许 1 百万，人口迁移允许 1 人，排放量允许 1 千吨，公路客运允许 1 百万人公里。各次测算均保留来源给出的总额。
- 需要核对上游时，在可使用 requests、openpyxl、beautifulsoup4、PyMuPDF 的环境运行 python countries/NZL/extract.py --fetch。脚本把还未获取的输入和候选 facts.json 写入 cache/candidate，不改发布快照。动态页面、SDMX 接口或 MPI 滚动链接可能更新，请核对日期、哈希、工作表和状态后再考虑采纳。要再次下载，可先把旧候选目录另存。制作时另用 verify.py --cache 将本机 27 份原始文件的提取结果与发布输入逐项比对。cache 及所有原报告不在分发包中。
- 其余 8 份文献通过公开页面逐项复核。表 B.1 用于重建发电量，其他 7 份用于佐证解释、交叉核对及案例。网页仅留 URL 和观测期，未将动态网页主张为固定版文件。

## 计算口径与版本

1. [气候摘要](https://niwa.co.nz/climate-and-weather/annual/annual-climate-summary-2025)报告的常年基准由 1981—2010 年改为 1991—2020 年，只比较七站年度均温。[统计局降雨指标](https://www.stats.govt.nz/indicators/rainfall-data-to-2025/)只比较 30 个站点的长期趋势，不推算全国年降雨量。温室气体排放选择未经季调、二氧化碳当量的季度记录。人口数采用 2023 年普查基准下的 2023 年 6 月和后续估计，未拼接旧基准。迁移统计按长期居留定义，单独标明初值。
2. [国际交通论坛年度趋势](https://sdmx.oecd.org/public/rest/data/OECD.ITF,DSD_TRENDS@DF_TRENDS,/NZL.A.....?startPeriod=2021&endPeriod=2025&format=csvfilewithlabels)按原年度标签，用 OBS_STATUS 区分公布、估计与暂定。2025 年内陆货运 28,168 百万吨公里等于 3,445 加 24,723。海运 TEU 和铁路集装箱货运吨数均止于 2024 年。[交通主管部门 2026 年 4 月报告](https://www.transport.govt.nz/assets/Uploads/Transport-Network-Performance-Report-April-2026.pdf)第 9、11、14 页可核对船舶访问量、六港自然箱以及四机场客流范围。NZTA 公共交通采用截至 6 月的滚动年登乘人次。车辆许可采用统计局月报 6 月数，核对各编码对应英文类别。
3. [海关旅客公报](https://www.customs.govt.nz/information-releases-and-legislation/statistics/passenger-statistics)按每月 Arrival 和 Departure 合计，逐月与 1,826 天的记录核对，五年 60 个月全部一致。2022 年报告页首写作 2022 年 1 月 9 日，与 12 月底结束的覆盖期冲突。来源栏只写年度版本，不猜测正确发布日期。报告文件名也可能与实际覆盖期不同。
4. [MBIE 2026 年能源报告](https://www.mbie.govt.nz/building-and-energy/energy-and-natural-resources/energy-statistics-and-modelling/energy-publications-and-technical-papers/energy-in-new-zealand/energy-in-new-zealand-2026/electricity)表 B.1 七列相加得 2025 年 44,140 GWh，与正文一致。按同版表内数字复算前四年，未混用历次初报。可再生占比直接采用正文。
5. [国民账户](https://www.stats.govt.nz/information-releases/gross-domestic-product-june-2026-quarter/)取 SNEA 滚动全年及 SNEQ 未经季调季度合计，保留 REVISED 标记与链式物量说明。[MPI 2026 年 12 月补充表](https://www.mpi.govt.nz/science/open-data-and-forecasting/situation-and-outlook-for-primary-industries-data)各表 U 至 Z 列只取截至 2026 年 6 月的观察值。园艺及林产品 2025 年出口总额为修订值。年度研发调查只用各年均覆盖的企业部门。
6. [财政部历史序列](https://www.treasury.govt.nz/publications/information-release/data-fiscal-time-series-historical-fiscal-indicators)采用最新年度实绩。核心政府费用、国防功能合计分别为 Spending 的 D、L 列。合并运营余额和 OBEGALx、OBEGAL 分别来自 Revenue, Surplus measures 的 D、E、F 列。对照[截至 2026 年 6 月财政决算](https://www.treasury.govt.nz/publications/year-end/financial-statements-2026)的合并余额和排除 ACC 后的口径。净债务第 K 与 L 列分开。OECD 2025 年援助按[国别简报](https://www.oecd.org/en/publications/development-co-operation-profiles_04b376d7-en/new-zealand_31b7d07e-en.html)标为暂定，按 2024 年价格及汇率的变化为 682.60 ÷ 782.92 − 1。
7. 取 EQC 与 NHC 三份年报现金流量表首尾两列 Actual，跳过预算列，支付转正。坎特伯雷重启案件按 NHC 2025/26 年报第 48 页指标 4.1.1。奥克兰住房支持按 2026 年 2 月 23 日累计进度。黑斯廷斯区年报 PDF 第 27 页道路恢复达到实质完工的项目为 135 ÷ 291，资金进度为 345 ÷ 800。案例不外推全国。

## 署名与再利用

This work is based on Stats NZ’s data which are licensed by [Stats NZ](https://www.stats.govt.nz/about-us/copyright/) for reuse under the [Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/).

This work is based on MPI data which is licensed by [Ministry for Primary Industries (MPI)](https://www.mpi.govt.nz/about-this-site/mpi-copyright) for re-use under the [Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/).

© Crown copyright。另见[财政部](https://www.treasury.govt.nz/copyright-and-licensing)、[海关](https://www.customs.govt.nz/about-us/about-this-website/copyright)、[MBIE](https://www.mbie.govt.nz/copyright)的许可范围与例外。数据已经过选列、翻译或汇总。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)标明来源、检索日期并在下游保留署名。[NZTA 网站](https://www.nzta.govt.nz/about-us/about-this-site)一般适用 CC BY-NC 4.0，仅引 3 种方式各 3 个年度的全国客流事实，未发布原表。其他机构仅引必要的公开事实。原报告、第三方材料与原数据权利不因项目代码许可而改变。
