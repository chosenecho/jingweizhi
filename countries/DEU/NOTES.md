# 德国专题

核对截至 2026 年 12 月 14 日（香港）。共 15 个领域、48 个来源、155 项指标、766 条观测及两个灾后恢复案例。136 项可完整比较 2021—2025 年，18 项含 2026 年数据。2026 年含年初人口、上半年铁路运输、年中财政债务与当季作物报告，均注明观察期。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/DEU/verify.py
python -B countries/DEU/generate.py
python -B countries/DEU/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 和 beautifulsoup4 的环境运行 python countries/DEU/extract.py --fetch。候选输入和比较文件存入 cache/candidate，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 德国原始材料与关键复算

- 德国气象局 CDC 三份年度表取 Deutschland 列，使用 2026 年 12 月 2 日生成版本。德国统计局交通表采用 2026 年 4 月 20 日版本。铁路货运全行业表止于 2024 年，全国客运表也止于该年。[德国跨方式表](https://www.destatis.de/DE/Themen/Branchen-Unternehmen/Transport-Verkehr/Gueterverkehr/Tabellen/gueterbefoerderung-lr.html)注 2 明确包含德国和外国货车，2024、2025 为暂定值。欧盟按登记国统计，二者不相减。
- [海运关系表](https://www.destatis.de/DE/Themen/Branchen-Unternehmen/Transport-Verkehr/Gueterverkehr/Tabellen/seeschifffahrt-grundzahlen.html)按运输关系统计，欧盟 mar_go_aa 汇总装卸作业。2025 年两者相差 284,404 − 279,595 = 4,809 千吨，与当年德国国内海运量吻合。德国统计局第 31 号航空公报与欧盟实际承运旅客统计在保留一位小数的百万人次精度上相符。
- 德国财政部五期月报取 Ausgaben nach Aufgabenbereichen 中的上年实绩 Ist 两列。引用 2022 年 9 月、2023 年 9 月、2024 年 8 月、2025 年 9 月、2026 年 9 月版。未采用当年预算 Soll 或年内进度。将德文千位点转换为整数，百分数小数逗号转换为小数点。仅取国防年度总额和份额以及经济合作与发展总额。它们属于联邦预算，另列欧盟 COFOG 的一般政府功能总额。2025 年联邦国防实际支出 66,999 百万欧元，较 2024 年增加 9,934 百万欧元。
- 莱茵兰-普法尔茨州两份年报分别核对第 91 页及第 6 页（PDF 第 8 页）的私人建筑申请与批准金额，再对照 2026 年 7 月通报。北莱茵-威斯特法伦州 2024 年 10 月 16 日材料第 1 页，私人及住宅企业支付率 686.6 ÷ 839.0，地方基础设施为 677.7 ÷ 2,753.7。均不外推全国恢复率。

## 署名和再利用

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。

© Statistisches Bundesamt (Destatis), 2026，依[联邦统计局来源署名要求](https://www.destatis.de/DE/Service/Impressum/copyright-allgemein.html)引用，署名包括 DLR、Intraplan、DIW 与 Stifterverband 等原始数据提供机构。Deutscher Wetterdienst (DWD), CDC OpenData，[使用说明](https://www.dwd.de/copyright)及 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。财政部与州政府仅引核实后的公开事实，未转发原报告。
