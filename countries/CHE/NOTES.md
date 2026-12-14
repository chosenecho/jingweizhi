# 瑞士 · Schweiz · Suisse · Svizzera · Svizra

## 瑞士统计范围和复算

- 从[联邦财政管理局历史决算](https://www.efv.admin.ch/de/zeitreihen-bundeshaushalt)选取功能支出表和资产负债表 P 至 T 列。原单位均为百万瑞士法郎，读入后保留三位小数。核验交通三项合计、总支出及两侧资产负债表。联邦及一般政府分别列示，两者不能加总。
- [道路局半年事故统计](https://www.astra.admin.ch/dam/de/sd-web/mLj7jKwYHeo8/Unfallstatistik%20Strassenverkehr%20-%201.%20Halbjahr%202026.pdf)只取同一页三个合计行。铁路准点率按 [SBB 全网停站定义](https://reporting.sbb.ch/de/puenktlichkeit)计算。瑞士莱茵港 2026 年 10 月月报取 1、2 页累计净货重及 7 页 TEU 总栏，未把铁路装卸加入水运计数。
- [联邦能源局自然年电量平衡表](https://pubdb.bfe.admin.ch/de/publication/download/12048#page=1)只用 KAL.-JAHR 行。毛发电量扣除抽水电量，加进口减出口等于境内总用电。扣除损耗后的 2025 年终端用电量为 57,970 吉瓦时。
- [2024 年夏季洪灾项目](https://www.glueckskette.ch/sammlungen/unwetter-schweiz-2024)和[冰川崩塌周年报告](https://www.glueckskette.ch/media/article/ein-jahr-nach-der-katastrophe-von-blatten-solidaritaet-wird-zu-konkreter-hilfe-fuer-die-bevoelkerung)为慈善救助方公开记录，区分已发应急款和后续核准援助。
- 瑞士本地资料仅摘取上述可核对的少量统计事实，保留权利主体和原件链接，遵循[联邦门户法律声明](https://www.admin.ch/de/rechtliches)及各发布机构条款。未随包分发原始文件、图表或通稿。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/CHE/verify.py
python -B countries/CHE/generate.py
python -B countries/CHE/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/CHE/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

- 2022 年 OECD DAC1 赠款等值口径 11010 总额为 4,497.19 百万美元。减去双边 11015 的 3,659.61 和多边 12000 的 830.05，差额为 7.53。另列的多边机构缴款 2100 为 837.58，与 12000 同样相差 7.53，故保留各项并单独校验差额，未擅自替换分类。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 资料再利用

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。

