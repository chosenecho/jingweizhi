# 经纬志研究方法与数据字典

## 先区分四类问题

|问题|主表与导出|解读|
|---|---|---|
|不同国家在同一口径下的变化|`observation_detail`、`international.csv`、`metadata.csv`|同一指标代码与年份下比较，保留发布机构的估计标记、单位及脚注|
|本国主管部门如何衡量变化|`national_detail`、`national_section`、`national_case`、`national_source`|名称仅在同一实体内唯一。每个值关联时期、状态、来源和定位说明。原件散列及表页信息按可获得情况提供|
|地方分布如何变化|`district_estimate`、`official_region`、`subregion_links`、`jp_regional_values`|模型估计和官方统计分开查阅，同一地名的年份、范围可能不同|
|变化能支持什么判断|`assessment`、`assessment_factor`、`models.json`|报告可算范围、原始输入、权重、上下界及敏感性。案例中的时间先后不能单独证明因果关系|

`schema.csv` 按 SQLite 表与视图逐列列出类型、行数、主键和非空属性。`spatial_catalog.csv` 将 GeoJSON 文件名对应到 GeoPackage 图层。`COVERAGE.md` 按版次列出覆盖情况。CSV 使用 UTF-8，其中绝大部分含字节顺序标记。行政区代码、三字代码及来源编号作为文本导入。

## 国家、指标与时间

世界名录按上游地图与统计代码匹配，保留国家、属地及部分统计单元。海峡群岛合并统计与直布罗陀没有独立的世界概览多边形，直布罗陀另有分区几何。名称优先中文，附英文、可用当地名称及代码，部分名称回退到英文。被排除地区不建立独立研究条目或专题。上游发布的其余地区总量不做推算扣除。地图边界为制图表达，不能用于判断主权或法律边界。

1. 跨国部分选用 [世界银行 WDI](https://datatopics.worldbank.org/world-development-indicators/)、[国际运输论坛](https://www.itf-oecd.org/transport-statistics)及 [Eurostat](https://ec.europa.eu/eurostat/web/transport/database) 的公开序列。2021 至 2025 年分别保存。WDI 取本版批量档，核对定义与许可，另用单项 API 对部分值交叉验证。同一机构的两种接口只能检查提取一致性。
2. 本国专题采用主管部门、统计局和国际组织公报。每节有中文解读、局限与证据编号。`national_series` 中的 `name` 需连同 `entity` 使用，`national_source` 的联合键为 `entity, id`。缺少原件散列的来源需要按链接与页码人工查证。
3. 年度表的“五年有值”仅指 2021、2022、2023、2024、2025 各至少有一个值，不保证方法稳定或五个完整自然年。按财年、作物年、阶段累计或调查时点发布的指标，以 `period`、`kind` 和 `note` 为准。2026 年单列，预测值、预算额和实现值保留原标签。缺测、未发布和口径中断均不填零。
4. 资料日期、观测期、查阅时间与版本日期各自保留。`sources.json` 与 `inputs.csv` 记录上游文件指纹。国别专题另用 `national_source.csv` 与专题的 `NOTES.md`。同一文件可支持多个观察值，逐项加总来源数不会得到独立机构数。

## 日本深度数据

- **年度与版本**　`jp_value` 记录年报、年鉴回列、快报和历史版本。`jp_current` 只取 `preferred = 1`。`jp_versions.csv` 展示重叠发布值。优先顺序依据指标选择相应主管部门资料及较新版本。日本财年通常为当年 4 月至次年 3 月。保留原表单位、基期与取整差异。
- **月度交通**　2021 年 1 月至 2026 年 9 月，铁路、公路、航空和内航各期快报按刊次逐月读取，共 80 个系列。另核对铁路和公路各年 12 月及本期最新月报所附历史窗口、内航各月月报。每个指标和月份优先采用可比月报，同类中使用较晚一期涵盖该月的表。快报继续保留。客座率以原表数值为准，兼容数字文本。区分同比和与 2019 年同月比较。公路周转量的百万单位换算为千单位，见 `source_value` 和 `source_multiplier`。月报取整后不能恢复更高精度。
- **月度汇编**　另选 [国土交通月例经济](https://www.mlit.go.jp/statistics/details/geturei_.html) 2024、2025、2026 年 11 月刊中的 64 项交通、旅行、建设与仓储资料。建设序列从后两期提取。最新数据月份逐项显示。航空快报的汇编样本有时只含指定公司，与所有日方航司的调查并列。`jp_month_detail` 额外保留 Excel 工作表、单元格或 PDF 页码和原表同比。网站 † 表示按本序列上一年同月复算，百分比指标用百分点变化。
- **两处月度例外**　[2023 年 11 月内航月报](https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040146738&fileKind=2)配套 Excel 内容标为 10 月，改读同一条目的 PDF 第 8 页，并核对总表。2024 年 12 月公路客运 2-3 表 B36 时间编码多一位，跳过该行，改用 2025 年 12 月刊明确标注的同月值。两个例外均在相应月份的来源弹窗说明。
- **人口与地区**　[2025 年国势调查](https://www.stat.go.jp/data/kokusei/2025/kekka.htm)采用普查时点。按 47 个都道府县、1,892 个地方统计单元展示，政令指定都市按区统计并剔除重复市级合计。地区统计从原表各列提取，指标名、源列、参考年与可用数见 `jp_regional_dictionary.csv`。代表气象站只描述站点。2024 年全国农作物播种延面积原表为 3,861,000 公顷，各地数加总少 620 公顷，保留差异。
- **交通与贸易**　国土交通省 [N02 铁路](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N02-2025.html)与 [N06 高速公路](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N06-2025.html)来源和范围各异。五期铁路资料保留各年站点记录，跨线同名站可重复，几何变动和代码变动不直接代表开通或停运。高速公路为单期快照。机场、港口、汽车运输、货物、[贸易](https://www.customs.go.jp/toukei/suii/html/time.htm)、食品平衡及制造业各用独立表，时间窗口不同。港口货物吞吐量、铁路运输吨数、吨公里和贸易金额不能直接相加。
- **灾后恢复**　安置人数、临时住宅户数、居民搬迁和财政拨付分别记录。历史地震为特定时空窗口内的目录，事件数不能替代风险预测。案例的观察期和适用范围见 `jp_cases.json` 及 `national_case.csv`。

## 地理处理与人口

所有交换矢量使用 WGS 84 经纬度，GeoJSON 坐标按经度、纬度排列，外环逆时针、孔顺时针。浏览器为 D3 球面投影保存相应绘制顺序。GeoPackage 有空间索引，适合 QGIS 加载。SQLite 研究库以属性和关系为主。各 GeoTIFF 的像元和无数据码请以文件的栅格元数据及“资料库”说明为准。

[自然地球](https://www.naturalearthdata.com/about/terms-of-use/) 1∶1000 万比例尺公路与铁路反映公开概览。分区长度按几何裁切和椭球测地线计算，精度受原始年代、岸线、插值和制图选择影响。图面长度、线段条数不能替代运营里程。世界图层与分区衍生件存在重复。没有匹配国界的线不强行归属。世界陆地高程来自 [NOAA ETOPO](https://www.ncei.noaa.gov/products/etopo-global-relief-model) 的聚合值，地球渲染适度强调地形起伏。日本另有地形、近似坡度、土地利用和人口 GeoTIFF。

[WorldPop R2025A](https://hub.worldpop.org/geodata/listing?id=136) 的分国数据采用联合国调整、约 1 公里分辨率的约束人口格网。按像元中心落入的制图单元累计正值，未匹配的部分保留为 `unassigned`，`matched_pct` 是人口总量的匹配比例。不能把残差分给相邻地区。2026 年为模型推算。缺少栅格、没有正值中心点、面积小于网格或边界不匹配时不提供地区估计。官方分区记录通过 `subregion_links` 与地图相连。遇一条官方合并记录映射多个多边形时，按统计代码去重，不能对展开连接结果直接求和。

行政区变化可能破坏年际可比性。韩国部分 2026 年组合地区、菲律宾新设地区、以色列统计基准转换、美国人口估计和日本普查参考日分别标注。菲律宾 2024 年地区数合计与官方全国数相差 1,708 人，后者另含未归入本地分区的境外人员。菲律宾分区公布数为按原表人工复核的转录，源站 PDF 未纳入原件哈希锁。

## 两套民用评价

1. **公共服务覆盖**按电力、清洁烹饪、基本饮水、基本卫生、网络使用和儿童免疫六项等权计算。各指标针对的人群不完全相同，平均值不能当作同时享有六种服务的人口比例。
2. **民生与发展能力**按经济与就业、家庭能源、饮水与卫生、数字普及、健康与免疫五个维度等权。每个维度内部等权，合计十项。百分比输入使用 0 至 100 的界限。实际人均 GDP、预期寿命与五岁以下儿童死亡率使用 2021 年有值样本的第 5 和第 95 百分位，采用包含端点的线性插值。界限固定，不随比较对象变化。高于和低于界限的值分别截到 100 和 0，儿童死亡率反向。
3. 正向标准化为 `min(100, max(0, 100 × (值 − 下界) / (上界 − 下界)))`。维度权重可以调整，零权重维度退出。正权重输入缺失时隐藏总分，分别把未知量置于 0、100 计算理论边界，并另列已知权重占比。敏感性区间来自逐个维度将其权重调整 ±20% 后重新归一化。该区间不表达概率。
4. 分数仅概括已有民用发展条件。近年缺数多时宜先选覆盖较齐的年度。2025 年本版没有任一条目具备两套默认模型中任意一套的全部输入。模型不预测危机结果、恢复时长或现实行动能力。

## 查询示例

使用 SQLite 只读打开 `atlas.sqlite`。以下查询分别核对一个日本月度指标、五个优先专题的年度覆盖、分区人口未匹配比例。

```sql
SELECT month, value, unit, status, issued, preferred, source_value,
       source_multiplier, sheet, cell, url
FROM jp_month_detail
WHERE metric = 'e0_100' AND month BETWEEN '2026-06' AND '2026-09'
ORDER BY month, preferred DESC, issued DESC;

SELECT entity, domain, COUNT(DISTINCT name) AS indicators, COUNT(*) AS observations
FROM national_detail
WHERE entity IN ('JPN','USA','KOR','PHL','ISR') AND year BETWEEN 2021 AND 2025
GROUP BY entity, domain ORDER BY entity, domain;

SELECT entity, year, ROUND(100 - matched_pct, 3) AS unmatched_pct,
       subregions_with_data, subregions
FROM district_coverage
WHERE year = 2025
ORDER BY matched_pct, entity;
```

## 版本对照

`changes.csv` 把本版与固定基线比较，或在完整重建时用 `--previous` 指定上一版数据库。覆盖跨国观测、日本年度首选值、日本月度首选值、其他国家专题年度值和日本地区概览的指定字段。几何图层用逐文件 SHA-256 和要素数单独对照。缺口、代码重分配、来源切换、精度变化与原表修订各有不同原因。相对容差 10⁻¹⁰ 或绝对容差 10⁻¹² 内标为精度差异。仅凭变动记录不能确定原因。
