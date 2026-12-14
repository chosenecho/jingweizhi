# 芬兰 · Suomi · Finland

## 本国资料与复算

- [芬兰统计局数据许可](https://stat.fi/en/about-us/get-to-know-statistics-finland/legislation/terms-of-use)为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。来源为 Statistics Finland，数据于 2026 年 12 月 14 日从 StatFin 接口下载。九份查询选择所列年度与季度，除原机构的指标外，中文译名、选列和派生比较均由本项目完成。其他机构材料只使用有明确出处的事实，原件不随包提供。
- 本国接口的 sources.json 链接直接给出各表变量及元数据。重新取数时，extract.py 中的 request_body 依据公布维度构造仅含公开分类代码的查询，按 json-stat2 返回值多维索引取数。年度选 2021 至 2025 年，12ra、12rb 选 2021 至 2026 年第二季度，157u 选同一时期每年第三季度。复核时原始查询与生成的九条查询参数逐项一致。
- 铁路表 12m5、12ra 指标说明注明客运量以千人次表示。以 2025 年客运周转量 5,428 百万人公里除以 89.72 百万人次，可复算平均距离 60.5 公里。12ra 已按 2026 年 11 月 5 日更正更新。上半年取 vuosikum 项，单季取基础项。欧盟与本国上半年客运量和周转量六年逐年相符，货运量于 2026 年相差 13 千吨，货运周转量相差 4 百万吨公里。年报 2025 年本国货运量比欧盟详细报表多 23 千吨、周转量多 9 百万吨公里，完整逐年差额见 verify.py。
- 公路表 12jx 用全部道路减去公路核对街道及私人道路。国内水运 12iq 用船舶与漂木核对总量，船舶再按沿海和内河拆分。季度表 157u 不含漂木，未与年度总数串接。国防职能占比使用 4,300 除以 159,790。
- 危机恢复案例分别引述保险行业协会 2012 年 6 月的复核和交通通信管理局报告第 23 页的公共交通应急支持。核准、支付与估算均按原机构用语区分。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/FIN/verify.py
python -B countries/FIN/generate.py
python -B countries/FIN/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/FIN/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 资料再利用

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。

