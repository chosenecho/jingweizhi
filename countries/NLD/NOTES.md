# 荷兰 · Nederland

## 本国资料与复算

- 荷兰中央统计局 CBS StatLine [86373NED](https://www.cbs.nl/nl-nl/cijfers/detail/86373NED) 发布七类车辆行驶里程估计，全部为暂定值。国籍按车辆牌照登记地，跨境行驶按地域拆分。各类车辆境内行驶里程只含荷兰境内部分，荷兰登记车辆全球里程还计入荷兰牌照车的境外行驶。两式分别按 0.1 百万车公里校验。
- [85528NED](https://www.cbs.nl/nl-nl/cijfers/detail/85528NED) 每年全年取 JJ00，前十月取 MM01 至 MM10，逐月按同一流向和货类加总，不取季度值。年表保留总量与分项各自取整差，原件回放按六年各十个月检查。四个流向、三个货类的最大容差分别为三个和两个显示单位，十个月累计按十次容差核对。欧盟表与 CBS 表 2021 至 2025 年货物量分别差 87、30、1、0、1 千吨，周转量分别差 13、3、1、1、0 百万吨公里。保留两条序列，未将差额强行归因于同一个因素。
- 铁路客运周转量中，国内和国际分项仅在 2024、2025 年发布，这两年检验总数。更早年份保留总数，未以零补分项。
- 人口增量与自然变动手工转录荷兰统计局前三季度表，末年为暂定。气候回顾分别列出自动站和 13 站降水均值。1953 年灾害时间据水务部门回顾。2021 年补偿据议会书面答复第 3 页。年度国防职能占比用 18,279 除以 497,477 计算。
- 数据来源 CBS，依据 [CBS 开放数据说明第 6 条](https://www.cbs.nl/-/media/statline/documenten/disclaimer-open-data-v-2.pdf#page=1) 按 Creative Commons 署名使用。2026 年 12 月 14 日选列、翻译和汇总。其他本地机构的资料仅摘录必要公开事实，不复制受保护的文字、表格或图像。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/NLD/verify.py
python -B countries/NLD/generate.py
python -B countries/NLD/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/NLD/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 资料再利用

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。

