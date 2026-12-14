# 挪威 · Norge · Noreg

## 本国资料与复算

- [SSB 统计库接口](https://www.ssb.no/en/api/pxwebapiv2)使用 GET 查询，数据、分类与时期一并保存在 JSON-stat 2 文件中。按各维索引还原，不补缺报。表 01222 只取全国 Region=0，各年第三季度。2025 年全年净迁移 22,324 加上调整 375 人，与欧盟人口平衡表比对。
- 表 03982 仅计上下车船飞机均在挪威的旅程，司机计入统计，修订版更新了出租车及部分定期水运数据。11403 取大陆运输方式，按装卸地限定境内，含外国登记工具所承担境内运输的选项以 InklKabotasje 标记。货物重量包括包装。航空货运量的百万吨单位精度不足，仅列周转量。表 12578 取登记车辆，全车龄。电动里程占比按相同车型、当年里程计算。
- 表 08307 电力总产出按水、风、太阳能、热力分项核对。总发电加进口减出口与总用电量比对，消费端另核净用电、抽水蓄能及损耗和统计差异。该口径和欧盟能源平衡表并列。市政供水 11787 取全国 EAK，不采用排除首都的汇总项，未选列所有去向。
- 一般政府收支直接用欧盟年度账户，债务取 gov_10q_ggdebt 的二季度末和四季度末，国防职能比重用 9,920.5 除以 221,049.9。灾害补偿取政府提交议会的两份报告，按支付年份分别列出，心理社会服务包含在预留拨款中。
- [挪威统计局使用许可](https://www.ssb.no/en/diverse/lisens)为 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。2026 年 12 月 14 日选列、翻译并交叉核算，保留 SSB 表号、版本与链接。其他政府及气象资料只记载必要公开事实，不随包提供原件。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/NOR/verify.py
python -B countries/NOR/generate.py
python -B countries/NOR/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/NOR/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 资料再利用

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。

