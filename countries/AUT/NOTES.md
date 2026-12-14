# 奥地利 · Österreich

## 本国资料与复算

- © STATISTIK AUSTRIA。按[统计局网站版权说明](https://www.statistik.at/ueber-uns/aufgaben-und-grundsaetze/rechtsgrundlagen/impressum)，准确署名后可用于商业和非商业用途。本项目对公开数据进行了节选、翻译、取整和加工。日期为 2026 年 12 月 14 日。其他权利人资料仅摘录必要事实，图片、标志和原始工作簿不分发。
- [铁路工作簿](https://www.statistik.at/statistiken/tourismus-und-verkehr/gueterverkehr/gueterverkehr-schiene)仅取首张表，不跟随外部链接。原文件为 ODS，选取 content.xml 内保存的数值，不执行公式。2021、2022 年值在 2023 年 10 月 27 日修订，2023 年少量缺报由统计局结合毛吨公里补估，2024 年值在 2026 年 4 月 29 日修订。按国内、跨境收发与过境分项核对合计。
- [道路年报](https://www.statistik.at/services/tools/serviceangebote/publikationen/detail/2448)中 T1 为总数，T10 按五类道路拆分，T11 按 Ortsgebiet 与 Freiland 拆分。分别对伤亡事故、死亡人数、受伤人数核对两套分类的合计。2026 年 11 月 13 日半年公报补入六年上半年序列，伤亡人数按死亡与受伤之和检查。
- 多瑙河总量和变动分别见 Tabelle1 第 11 至 12 行。全程周转量减境外段等于境内段，取百万吨公里再核对欧盟表。七八月快报属于前八月累计的一部分。民航快报使用第 2 页全国行。一般政府国防职能比重按 3,339.5 除以 273,191.5 计算。
- 气候基准按 GeoSphere Austria 采用 1961 至 1990 年。自然灾害案例分别引用下奥地利州 2025 年 6 月报告第 3 页与 ÖBB 2024 年 12 月恢复公告。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/AUT/verify.py
python -B countries/AUT/generate.py
python -B countries/AUT/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/AUT/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 资料再利用

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。

