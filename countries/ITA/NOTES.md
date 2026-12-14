# 意大利专题数据核查记录

截至 2026 年 12 月 14 日（香港），15 个领域共 55 条来源、184 项指标和 899 个观测。169 项覆盖 2021 至 2025 年同类时段，21 项已含 2026 年数据。上半年铁路、年初人口、年中债务以及报送中的作物统计按各自时点或期间使用。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/ITA/verify.py
python -B countries/ITA/generate.py
python -B countries/ITA/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 和 xlrd 的环境运行 python countries/ITA/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

其中 40 份原件有 SHA-256，包括 27 份欧盟统计局数据、2 份 OECD / ITF 年度文件、9 份意大利统计局年鉴工作簿和 2 份事故报表压缩包。只有旧版事故原件重读需要 xlrd。本地离线生成和常规核验均不读取原件。

## 国内来源的选取及复算

- [意大利统计局年鉴](https://www.istat.it/produzione-editoriale/annuario-statistico-italiano-2026/)于 2026 年 11 月 30 日发布。工作簿仅取全国总行或全国历史序列。脚本读取 XLSX 中已保存的单元格值，不运行公式。序列中的定位字段记载表名、行列和计算方式。
- 林火表 AMB_017 的前四年取第 17 至 20 行，2025 年取第 51 行。按表注，平方公里转公顷会引入差异。公布总面积减去林地和非林地之和，2024 年为 0.35 公顷，2025 年为 6.10 公顷，未擅自配平。年均气温和降水按 ISPRA 截至 2026 年 9 月 30 日更新的 1991 至 2020 年气候基准。市镇城市化表 TER_008 的 2025 年末人口数据为暂定值，均按市镇分类。
- 年鉴 SER_010、SER_011 的 2023 和 2024 年客车、货车千列车公里，与欧盟表 rail_tf_trainmv 的 TRN_PAS 和 TRN_GD 两列逐年核对。2025 年货物平均运距用 23,299 百万吨公里除以 93.269 百万吨。铁路基础设施长度另分 ITF 逐轨累计长度和 [RFI 公司管理的营业线路](https://www.rfi.it/it/rete/la-rete-oggi.html)，后者包括 70 公里境外线路。
- [2025 年交通事故报表](https://www.istat.it/comunicato-stampa/incidenti-stradali-in-italia-2025/)的 2025_capitolo 1.zip 中取 1.6 与 1.1。2021 年取[上一版](https://www.istat.it/comunicato-stampa/incidenti-stradali-in-italia-2024/)的同名表。每次重读原件会检查两个版本 2022 至 2024 年共 39 个重叠数值，五年中各年三类道路的事故起数、死亡和受伤人数分别与全国合计核对。民航统计按 ENAC 的机场汇总和欧盟承运旅客分列，ENAC 2024 年报脚注 16 说明了去重与否。
- 年鉴 IND_001 第一张表使用第 13 至 27 行中选取的未经工作日调整的年度生产指数。AMB_023 以及 AMB_024 在全国住户调查中合并非常和比较两档。政府社会保护给付按 CON_016 的各年八类给付除以同期总给付，取三位小数后核对合计。该表 2026 年 4 月版覆盖一般政府作为给付部门。国防预算仅手工选列[众议院 2026 年 7 月 17 日决算说明](https://documenti.camera.it/leg19/dossier/testi/DI0206.htm)表 4 最终核定预算合计，未与职能分类拼接。
- [震后重建专员技术说明](https://sisma2016.gov.it/wp-content/uploads/2026/11/Nota_tecnica_risposta_piattaforma_Cgil_Nov2026.pdf#page=12)第 12 页 A7 的工程时点与受助家庭时点各自保留。洪灾案例用大区政府 5 月公布的完工工程数量及 8 月披露的补助发放金额。后者发放占批准比重用 219 除以 349 计算。

## 许可与出处

Istat 原创统计根据[意大利统计局使用条款](https://www.istat.it/note-legali/)适用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。保留发布者、表名、版本和链接。项目做了选列、比例计算、单位调整和中文翻译。涉及其他权利人的材料及另有标注的来源仅引述必要公开事实，遵守各机关条款。未收录工作簿原件、标志、全文及个人记录。

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。
