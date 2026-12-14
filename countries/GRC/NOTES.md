# 希腊 · Ελλάδα

## 原表与口径

- [希腊统计局 ELSTAT 道路事故月表](https://www.statistics.gr/en/statistics/-/publication/SDT03/2026-M09)读取 Sheet1 的 B 至 E 列。逐月核对日期，按 1 至 12 月、1 至 9 月、7 至 9 月分别相加，含星号的月份将相应合计标为暂定。复算结果与[快报](https://www.statistics.gr/documents/20181/c56203f7-42ec-d44c-2d52-8c6dc7d0d799#page=1)第 6 页表 3 中 20 个值核对。ITF 的 2025 年数据比 ELSTAT 多 2 人，两项按原发布值列示。
- [希腊港口季报](https://www.statistics.gr/documents/20181/15f469f5-2d29-9d0f-bd87-e5862b65c25d#page=1)表 1 至 3 的国内与国际合计逐年核验，仅用全国总行。列车投诉按 [RAS 表 1 至 2](https://ras-el.gr/wp-content/uploads/2025/07/activity-report-on-rail-passengers-rights-and-obligations-2023-2024-of-regulatory-authority-for-railways-ras_final.pdf#page=8)核对按期、逾期和未回复之和。[央行旅行服务简报](https://www.bankofgreece.gr/en/news-and-media/press-office/news-list/news?announcement=b2377b1d-1d1e-4380-8f23-eeb3d9a45250)中 2026 年前九个月旅行收入减支出为 18,808.2 百万欧元，公布顺差 18,808.1，保留舍入差异。
- 洪灾追踪按[家庭用品补助公报](https://civilprotection.gov.gr/deltia-tupou/emprosthobaris-ylopoiisi-shimaton-kratikis-arogis-sti-thessalia)，野火项目按[企业专项补助实付公报](https://civilprotection.gov.gr/en/deltia-tupou/koino-deltio-typoy-ypoyrgeioy-ethnikis-oikonomias-kai-oikonomikon-klimatikis-krisis-kai-politikis)。不将单一地区项目外推为全国年度受助量。
- Source: ELSTAT。依据[统计局再使用政策](https://www.statistics.gr/documents/20181/1412250/Copyright_Reuse_Policy_EN.pdf#page=1)选取、加总和翻译统计事实，ELSTAT 对本项目改编结果不承担责任，第三方内容与徽标不在授权范围内。其他机构仅摘录必要的公开事实，未分发原件。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/GRC/verify.py
python -B countries/GRC/generate.py
python -B countries/GRC/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/GRC/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 资料再利用

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。

