# 法国专题数据核查记录

检索截止 2026 年 12 月 14 日（香港）。覆盖 15 个领域、47 条来源、186 项指标和 939 个观测。178 项指标具有 2021 至 2025 年连续五个对应时段，20 项已含 2026 年。取水止于 2023 年，汽车制造和欧盟政府职能表止于 2024 年。2026 年只有年初人口、上半年铁路、年中债务和当期作物，不能当作全年终值。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/FRA/verify.py
python -B countries/FRA/generate.py
python -B countries/FRA/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/FRA/extract.py --fetch。候选输入和比较文件存入 cache/candidate，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 法国统计的地域、单位及版本

- 在 35 个带摘要的源文件中，26 个为欧盟统计局数据集，2 个为经合组织和国际交通论坛下载，7 个为法国原始工作簿。工作簿通过 Python 标准库读取 ZIP 内的 XML 和已保存的单元格值，不执行电子表格公式。每项指标均标明工作表和单元格。独立的年度道路公报、解读文件和案例仅引用少量可核实事实，不随包分发。
- 2026 年 1 月 13 日发布的 Insee 年初人口表适用法国国内定义，含马约特，不含法属圣马丁。欧盟人口平衡表含法属圣马丁，按人记录。人口覆盖见[法国提交给欧盟统计局的元数据](https://ec.europa.eu/eurostat/cache/metadata/en/demo_gind_esmspop_fr.htm)。自然变动与净迁移及统计调整之和等于相邻年初的人口差。两套总量还受取整及更新日期影响。
- 法国生态转型主管部门统计局（SDES）2026 年气候关键数据表选第 21 页原数，1961 至 1990 年为基准期。11 月勘误涉及其他页面。气温与[法国气象局的年度回顾](https://meteofrance.fr/actualite/publications/2025-les-bilans-climatiques)交叉核对。
- [2025 年交通年报](https://www.statistiques.developpement-durable.gouv.fr/bilan-annuel-des-transports-en-2025)采用 12 月 3 日修订的客车数据。网络表、伤亡表、货运表和旅客表按各表地域取值。客运汇总把有轨电车计入公路公共交通。轨道合计含地铁，表 6.3 的铁路客运合计不含地铁。按表 5.3-b 的多式联运同比增量除以表 5.1-a1 的铁路同比增量，得到 2025 年铁路货运增量中的联运份额。表 5.1-a1 内各运输方式合计不含输油管道，采用工作簿各年直接数，正文概述的同比值不用于反算。
- 公路合计减去本国和外国登记车辆两项，在 2023、2024 年分别为 +10.582 和 −21.118 百万吨公里，其他三年为零。保留表 5.1-a1 第 10、11、19 行原值，未把差额分摊给任一组。复核时用直接合计加上铁路、内河与第 35 行核对，允许换算后千分位舍入。对民航表 6.4-a 用本土和海外两项之和减去两地之间客流，逐年复核全国合计。
- 道路交通事故死亡按法国部际道路安全观察局（ONISR）各年终报核对。2021 年海外分项为 183 加 92 人，之后四年取公报海外合计。海外数加上交通年报中本土事故后 30 日内死亡人数须与 ONISR 全国合计一致。该全国范围包括海外集体和新喀里多尼亚，不能直接除以 Insee 人口表的全国人数。
- Insee 在 2026 年 12 月 2 日发布[一般政府支出分项解读](https://www.insee.fr/fr/statistiques/9164148)，12 月 3 日发布 T_3301 原表。取 OTE 总支出，按政府职能代码筛选。由十亿欧元换为百万欧元，保留原表有效精度。欧盟 10 月版同类职能支出作为较早版独立记录。国防项仅取年度全国 GF02 支出。
- 马约特灾后客户复电与临时医院接诊来自[法国内政部一周年说明](https://www.interieur.gouv.fr/actualites/actualites-du-ministere/se-reconstruire-apres-chido-et-dikeledi-bilan-detape-a-mayotte)。风暴重建的执行进度取自[大区审计报告](https://www.ccomptes.fr/sites/default/files/2025-10/PAR2025-0899.pdf#page=25)第 25 页，第二份合同以 1,140 万欧元除以 4,520 万欧元，结果约为 25.2%。

## 法国部分再利用说明

Insee 数表依[官方转载说明](https://www.insee.fr/fr/information/2008466?page=copyright.htm)使用。SDES 原创统计依[主管部门版权说明](https://www.statistiques.developpement-durable.gouv.fr/mentions-legales)使用。适用法国开放许可证 2.0 的部分保留原机构、出处及更新时间。选列、单位换算、加总和中文分析由本项目完成。原表列明的第三方权利及特别限制仍适用。未复制新闻稿、报告全文、图表或标志。

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。
