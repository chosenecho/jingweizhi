# 丹麦 · Danmark

## 本国资料与复算

- [丹麦统计局 StatBank 接口及使用说明](https://www.dst.dk/en/Statistik/hjaelp-til-statistikbanken/api)确认统计数据署名使用，对应 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。2026 年 12 月 14 日下载、选列、汇总、核对并翻译，保留表号、版本、全国筛选条件和链接。其他机构材料只摘录公开事实，不复制其报告或图件。
- 本国 CSV 采用分号分隔，按代码作为字符串保留前导零。FOLK1A 选当年第四季度首日全国人口。BANE41 和 VEJ11 均按 1 月 1 日统计，故可早于年度交通量获得当年值。轨道客运为 BANE21 年度、BANE25 第三季度，表中地铁、市郊列车和轻轨按全国运输类别选取，不单独发布城市数据。
- 2021 至 2025 年丹麦统计局轨道客运量减地铁和轻轨后，与欧盟铁路详细报表分别相差 0、负 1、0、0、0 千人次。BANE1 减欧盟表的货运周转量分别为 0、0、负 1、负 16、0 百万吨公里。BANE9A 单独统计第三季度，不与年度表拼接。国防职能占比以 7,234.6 除以 186,069.1 计算。
- VEJ11 两种道路分组分别核对全国里程。UHELD10 只选全部车辆、全部事故及对方类别，按 11 个互斥情形求和，2021 年与 ITF 死亡总数核对。SKIB31、SKIB33 仅取国内渡轮合计 10002，第三季度逐年检查 7、8、9 月齐全。VANDRG2 以千立方米列示，水账户中的自取水与购水按行业分别核算。统计公报另列田间灌溉部分。
- 气候数据取 DMI 报告第 6 页。委员会对 2023 年灾情的回顾第 5 页提供截至 2025 年 10 月 6 日的办理进度，2024 年报告正文第 6 页另有洪水理赔进度。核对各状态件数之和。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/DNK/verify.py
python -B countries/DNK/generate.py
python -B countries/DNK/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/DNK/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 资料再利用

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。

