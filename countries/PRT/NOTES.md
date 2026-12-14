# 葡萄牙 · Portugal

## 地域与期间

- [气候公报](https://www.ipma.pt/resources.www/docs/im.publicacoes/edicoes.online/20261109/gUGpDBOpwsfOzIULcCAJ/cli_20251229_20261231_pcl_aa_co_pt.pdf#page=5)第 5 页及自然与森林保护研究所[2025 年第 5 期火灾报告](https://www.icnf.pt/api/file/doc/966ead6820230a66#page=3)均指葡萄牙大陆。采用 2021 至 2025 年同为前八个月的历史数据，2026 年另核对[同期公报及 10 月中旬更新](https://www.icnf.pt/florestas/gfr/gfrgestaoinformacao/grfrelatorios/areasardidaseocorrencias)。林分、灌丛和农业用地之和与过火合计逐年核对。
- [道路安全局公报](https://observatorioansr.pt/wp-content/uploads/2026/07/Relatorio-Anual-de-Sinistralidade-24h-e-fiscalizacao-rodoviaria-de-2025.pdf#page=16)表 3 含大陆及两个自治区。2025 年 450 人死亡、2,863 人重伤和 45,724 人轻伤，合计 49,037 人。ITF 较早年份死亡数与 24 小时表不同，例如 2024 年为 618 和 477，不跨来源计算变化率。
- [能源与地质总局](https://www.dgeg.gov.pt/pt/estatistica/energia/publicacoes/estatisticas-rapidas-das-renovaveis/)2026 年 10 月第 263 期附表 Quadros 取 I 至 M 列为历史年，N 列的装机是 10 月末数据，电量依 B388 脚注指 2025 年 11 月至 2026 年 10 月。七项分量按原表整数各可有 0.5 单位舍入，另与同一表区域分组的全国合计核对。风电和光伏与 Eurostat 的年度差额均在 1 吉瓦时内。
- [预算执行表 21](https://www.eo.gov.pt/execucaoorcamental/SintesedaExecucaoOrcamentalMensal/2026/novembro/1126-SinteseExecucaoOrcamental_outubro2026.pdf#page=41)减收规模与支出合计 636.9 百万欧元，公布总影响 636.8 百万欧元，保留 0.1 差异。家庭修复支出占实际支出比重以 101.3 除以 398.8 计算。
- 葡萄牙机构只选列少量可核对的公开统计事实与自行撰写的解释，注明原表、单位、链接及口径，遵循来源方许可，不随包分发第三方通稿或原件。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/PRT/verify.py
python -B countries/PRT/generate.py
python -B countries/PRT/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/PRT/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在相应两季或三季都有数时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

## 资料再利用

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。

