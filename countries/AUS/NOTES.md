# 澳大利亚专题核对说明

资料截至 2026 年 12 月 14 日（香港时间）。15 个领域共 120 个序列和 663 条年度观测。115 个序列覆盖 2021—2025 年，77 个序列还包括 2026 年。数字均按实际观察期记录。年中发布的季度指标未扩展为全年估计。

## 离线复现

在项目根目录运行下列命令，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/AUS/verify.py
python -B countries/AUS/generate.py
python -B countries/AUS/verify.py
~~~

- generate.py 从 facts.json、transport.csv 和代码内气候及公路里程摘录生成 profile.json。verify.py 会重建内存版本并逐项比对，核对年度、来源、数字、五年覆盖和九组加总关系。公路、铁路、沿海水运及人口加总允许 0.1 个原表单位的舍入差，援助允许 0.01 百万美元。
- facts.json 收录 11 个输入的署名、版本、直链、原始字节 SHA-256 和 71 个筛选后的年度序列。每年另表或有修订时，先读取 refs 中的覆盖字段，再使用该序列的默认出处、定位及状态。
- transport.csv 是 UTF-8 竖线分隔表，供构建脚本读取。前七列为领域编号、印刷页、表号、中文指标、单位、原表列名、口径代码，后六列为 2021—2026 年数据，空白表示无该期。口径代码在 generate.py 的 METHODS 中定义。45 行均按年鉴原列顺序核过逐年数值，另两项单年道路里程见表 4.1a。
- 临时工作区 cache/ 不随包发布。制作时另用 verify.py --cache 对本地 11 份原始输入重算，并与年鉴各原行的数字转录核对。这个选项依赖制作环境的中间材料。常规验证不需要这些材料，也不请求网络。
- 需要从官方重新取数时，在已提供 requests、openpyxl、beautifulsoup4 和 PyMuPDF 的环境运行 python countries/AUS/extract.py --fetch。它把尚未获取的输入和候选 facts.json 存到 cache/candidate，原始文件若已存在会沿用。重新获取时可先另存该候选目录。对照脚本报告、表头及口径后再决定是否替换发布输入。气象声明、交通年鉴与两个州级案例按 profile.json 内 URL 及表号人工复核。动态页面可能滚动更新，不能用网页当前值倒改历史截点。

## 取数与计算边界

1. [澳大利亚统计局](https://www.abs.gov.au/)国民账户、能源与水账户、大田作物按截至当年 6 月的财年。例如 2026 即 2025–26 年度。国民账户取 2026 年 10 月 23 日版。剔除价格影响的行业增加值取链式物量，贸易收支取现价出口减进口。2026 年为 680,766 减 704,535，得到 −23,769 百万澳元。区域人口以 6 月为准，八个首府都市区之和只除以同工作簿的全国人口。年末出生、死亡和迁移按自然年四季合计。气候声明按自然年，与财年水账户降雨单列。
2. [BITRE 2026 年鉴](https://www.bitre.gov.au/resource/infrastructure/australian-infrastructure-and-transport-statistics-yearbook-2026)于 12 月 11 日发布。财年客货运与 1 月 31 日登记车辆、自然年事故分列。表 1.1 同口径铁路份额为 448.3 ÷ 794.3，铁路散货比为 414.9 ÷ 448.3。2024–25 年的铁路货运量在表 1.1 和 5.3 分别为 446.7 与 447.7 十亿吨公里，保留前者与各方式整体比较。道路长度来源于年鉴汇总的 [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，仅用全国两项统计，无地图或路段记录。
3. [联邦决算](https://archive.budget.gov.au/)附录 A 选 2021–22、2023–24、2025–26 三版，每版读取前财年和当前财年的 Outcome 列，跳过预算估计列。附录 B 用 2025–26 最新历史表。现金余额与按权责发生制统计的费用分开。功能分类的国防只引用联邦年度合计。债务与 GDP 比率保留 9 月决算口径。2025 年援助采用 OECD DAC1 暂定数，原美元单位与联邦费用的澳元不同。
4. [昆士兰重建局年报第 13 页](https://www.qra.qld.gov.au/sites/default/files/2025-09/Annual_Report_2024-25_0.PDF#page=13)所列 629 套已拆除或移走，加后续 56 套等于已回购 685 套。另据[新南威尔士州北河项目](https://www.nsw.gov.au/departments-and-agencies/nsw-reconstruction-authority/northern-region/northern-rivers/our-progress)截至 2026 年 11 月 30 日的阶段计数，接受 912 份，报价 1,008 份。网页注明的比例与两数直接相除不一致，故只引用计数。两州均缺少相同口径的长期住户跟踪，不合并成全国成效。

## 再利用

[ABS 版权说明](https://www.abs.gov.au/website-privacy-copyright-and-disclaimer)与 BITRE 年鉴第 2 页说明一般适用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，按各自署名、第三方及特别声明执行。© Commonwealth of Australia。本专题选列、翻译并自行计算，未复制原版图表、标志和报告。[OECD 条款](https://www.oecd.org/en/about/terms-conditions.html)适用于 DAC1 数据，后续引用应保留来源、检索日期及署名义务。其余材料仅引用少量可核验事实，各条来源的 terms 与 url 详见 profile.json。代码许可不覆盖第三方资料。
