# 西班牙专题数据核查记录

查至 2026 年 12 月 14 日（香港）。15 个领域、54 条来源、213 项指标、1,064 个观测。194 项有 2021 至 2025 年连续五个可比时段，32 项已有 2026 年观测。年初人口、年中债务、前三季度铁路、前十个月公共客运及暂报作物量都保留各自时点。部分制造业细分只到 2024 年。

## 离线生成及审校

在项目根目录依次运行，仅需 Python 3.12 标准库。

~~~powershell
python -B countries/ESP/verify.py
python -B countries/ESP/generate.py
python -B countries/ESP/verify.py
~~~

sources.json 给出机构、版本、链接和再利用说明，extract 为真表示机器提取。facts.json 是审定的数值输入，附对应源文件的 SHA-256。euro.py 申明选取的指标、单位和统计维度。extract.py 还处理本国数据。generate.py 将选列结果、另行核对的公开事实和案例组合为 profile.json。单年来源、定位或状态以 refs 中的覆盖字段为先，未指定的字段沿用该序列默认值。

verify.py 重建并比对完整发布文件，检查名称、年份、领域、来源、全部数值、覆盖率及分项与合计关系。数据发布时可能已取整，金额、运输和人口分项通常允许相差 1 个原表单位，美元援助允许相差 0.01 百万美元。另有基于当年资料的专门核算。

要与原件交叉检查，在具有 requests 的环境运行 python countries/ESP/extract.py --fetch。可设置环境变量 JINGWEIZHI_CACHE 指向本国专用原件目录，默认使用本目录内的 cache。候选输入和比较文件存入该目录下的 candidate 子目录，脚本跳过已存在的候选原件，不改发布快照。需要重新下载时先另存候选目录。公开网页和欧盟接口会更新，取数脚本不替代对版本、报送范围和历史修订的复核。制作时另用 verify.py --cache 回放本机原始文件。cache/ 不随包发布，常规离线验证不请求网络。

## 国际统计的可比性

- 欧盟统计局 JSON-stat 读取顺序由 id 及各维 category.index 确定。每次固定全国 geo 或 rep_mar，输出定位列出数据集代码和指标维度。年度表按自然年取数。季度货运和客运仅在一、二季度都存在时相加，年中债务只取第二季度末。空缺与限制发布项不补零。原值标为 p、e、i、b、d 时分别注明暂定、估计、统计机构插补、序列断点和定义差异。
- [铁路报送范围](https://ec.europa.eu/eurostat/en/web/transport/information-data/railway-transport)中年度详细报表与简表取数范围不同。国际和过境货物分列，客运人次和人公里不混算。按[欧盟公路货运口径](https://ec.europa.eu/eurostat/web/transport/information-data/road-transport)选车辆登记国维度。港口总吞吐量按装卸统计，航空实际承运旅客不计直接过境者。
- 国民账户进出口、一般政府财政和研发金额按当年价格，行业实际增加值为 2020 年参考价链式物量。固定资本形成有全经济与一般政府两个口径。能源进口依存度按净进口与可用能源量之比。最新年度作物报送数据会修订，欧盟标准含水率下的产量可能有别于本国贸易或收成统计。
- 官方发展援助只取 DAC1 的 FLOW_TYPE=1160 赠款等值。现价本币、现价美元、2024 年价格和汇率美元分开，2025 年按 OECD 国别简报标为暂定。国际交通论坛的空缺年份保持缺报。

31 份带 SHA-256 的机器输入包括欧盟统计局的 25 份 JSON-stat、OECD 和 ITF 年度表、INE 客运表的 CSV 和 JSON 两种下载、DGT 事故历史工作簿及 IGAE 政府职能工作簿。在 Windows 上，重新获取 INE 和 IGAE 的文件采用系统 PowerShell 的 Invoke-WebRequest，使用系统受信任的证书。验证重建无需联网。

## 本地数据和核验差异

- [西班牙国家气象局](https://www.aemet.es/es/nota_legal)年报逐年核对半岛地区年平均气温与年降水量，取 PDF 第 2 页、第 6 页，2021 年降水在第 7 页。注明 PDF 元数据的最后修改标记。2023 年起基准期变化，未把两种距平拼成同一序列。© AEMET。Fuente: AEMET。
- [INEbase 表 20239](https://www.ine.es/jaxiT3/Tabla.htm?t=20239)采用 2026 年 12 月 11 日更新的全国公共客运月报。CSV 分号分列，点号为千位分隔。选 Viajeros transportados，按千人次直接加总。以 Tempus 接口的 25 个序列逐月核实 2021 年 1 月至 2026 年 10 月共 1,750 个观测。两种下载是同一机构的同一表，不能当作独立调查。TV1316 在 2021 年 2 月、2023 年 12 月、2026 年 4 月以及 TV1311 在 2022 年 1 月、8 月、10 月、2024 年 4 月、10 月、2025 年 4 月、12 月，CSV 均比 JSON 高 1 千人次。定位及验证记录了这十处例外，统一采用 CSV。
- 2023 年 7 月，INE 城际铁路合计为 52,128 千人次，市郊、中途、长途依次为 45,785、4,459、3,884 千人次，三项和高出 2,000 千人次。两种下载均如此，未改原报。月表全年和十个月累计时，通常允许总分项在 4 千人次以内的舍入差。2023 年这两项差额单独核对，分别为 −2,000 和 −2,001 千人次。2025 年采用本次下载的月度更新数，早于本次下载的全年初值只供参考。
- [西班牙交通总局](https://www.dgt.es/contenido/aviso-legal/index.html)12 月 3 日发布历史终表。只摘列全国合计、城市道路和城际道路统计事实。三类受伤和死亡记录分别与总量核对，不涉及个人资料。DGT 与 ITF 路网表的年份不同，不能用缺报年份的道路长度计算事故率。
- [一般政府职能表](https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Contabilidad/ContabilidadNacional/Publicaciones/Paginas/iacogofseries.aspx)选各年度的第 9 行总支出及分项。年表 2025(P) 表示暂定。每年总支出与欧盟表 gov_10a_main 核对。职能分组取 IGAE 2026 年 11 月 30 日更新版，与欧盟 10 月 21 日职能表分列。两者的 2024 年部分明细存在修订差异。国防只取全国年度 COFOG 02 汇总。
- [2022 年](https://www.ine.es/dyngs/Prensa/ESSA2022.htm)和[2024 年](https://www.ine.es/dyngs/Prensa/ESSA2024.htm)供水终报均按百万立方米。前期供入量 4,252，后期 4,267。后期公报文字称降低 0.3%，方向与两期表内绝对数相反。未自行改写来源，也不使用该增速。登记量、实际损失及表观损失的和与两期供入量一致。
- 洪灾复原案例从[政府更新报告](https://www.lamoncloa.gob.es/info-dana/Documents/dana-actualizacion-datos-gobierno-02092026-13-30.pdf)第 2、5 页核对保险申请及供排水恢复补助，另据第 11 页确认受灾市镇范围。拉帕尔马重建采用 2026 年 2 月 12 日该部门公告中的预付款，全国总补助和各项分配不重复计算。

## 来源署名

Elaboración propia con datos extraídos del sitio web del INE: www.ine.es。INE 自有统计依[再利用说明](https://www.ine.es/aviso_legal/)使用，通常适用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，保留特别声明和第三方权利。财政表来源为 Intervención General de la Administración del Estado，依据[财政门户条款](https://www.igae.pap.hacienda.gob.es/sitios/igae/es-ES/Ayuda/Paginas/AvisoLegal.aspx)注明来源。其余材料按机构要求只列必要事实，不分发原表、标志、报告或网页。所有中文翻译、选取与计算由本项目完成。

© European Union, European Commission, Eurostat。欧盟统计资料依[再利用条款](https://ec.europa.eu/eurostat/help/copyright-notice)署名，保留各数据集的第三方例外。OECD 与 ITF 资料按[OECD 使用条款](https://www.oecd.org/en/about/terms-conditions.html)在后续使用时保留来源、数据集名称、链接和检索日期。上述资料于 2026 年 12 月 14 日查阅并选列、翻译，部分指标经过加总或计算。代码许可不改变数据及第三方原件权利。
