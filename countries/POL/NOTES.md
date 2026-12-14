# 波兰 · Polska

## 本国资料与复算

- 波兰中央统计局 GUS 于 2026 年 9 月 30 日发布[2025 年交通年报](https://publikacje.new.stat.gov.pl/portal-publikacje/transport-wyniki-dzialalnosci-w-2025-r)，选取压缩包中的 Podstawowe informacje o transporcie.xlsx 共三张表，提取 J 至 N 列。按单元格原值读取，不执行工作簿代码。铁路货运量及周转量选表 2 上行，按表注 h 排除调车，公路企业客运按表注 m 排除城市公交和从业不超过 9 人的企业。表 3 机场和海港流量按表注 n 只取国际旅客。
- 检查公路货运量与周转量的营业、自营分项。道路事故、死亡、受伤、公路货运周转量与 ITF 全五年逐项核对。内河航道 2021 年 ITF 为 3,767.8 公里，GUS 为 3,768 公里，按 GUS 整公里精度核对，高速公路按 ITF 整公里精度核对。海港表 2025 年保留 8 千吨统计差。铁路电气化率用 12,361 除以 19,665，不以轨道长度为分母。年度国防职能支出占一般政府总支出，统一取当年欧元金额。
- IMGW 的 1 月回顾和气象年鉴降水区域均值相差 19.3 毫米，分开收录。人口统计按 GUS 第 3932 号定义区分国际常住人口。两组洪灾资料分别核定 2024 年的已支付援助、2025 年底的工程完成额，未把后续计划计入。
- 参阅 [GUS 公共部门信息再利用说明](https://bip.stat.gov.pl/kontakt/ponowne-wykorzystywanie-informacji-sektora-publicznego/)。2026 年 12 月 14 日选取全国统计数字、核算并译为中文，保留 GUS 标识文字、来源与发布时间。气象及其他部门文字仅摘录必要公开事实，不收录图片、标记、原报告或原始表格。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/POL/verify.py
python -B countries/POL/generate.py
python -B countries/POL/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/POL/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 资料再利用

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。

