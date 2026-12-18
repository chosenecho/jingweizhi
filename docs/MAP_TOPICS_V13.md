# v13 地区统计与双边货物贸易

2026 年 12 月 15 日采纳。保留 v12 的 15,092 条专题记录及原来源、时期和标记，新增 910 条无坐标目录记录。专题记录总数增至 16,002 条。新增四类均为统计单元，不计为设施。项目的 249 个实体及排除规则不变。浏览器可在专题中筛选国家、记录年和无坐标记录，导出时查看 properties。统计对象不参与选区落点、相交或面积分摊。

| 新类别 | 来源与年度 | 对象数 | 项目实体数 | 范围与缺口 |
| --- | --- | ---: | ---: | --- |
| 科技产业统计 | [Eurostat htec_emp_reg2](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/htec_emp_reg2?lang=en&time=2025&sex=T&unit=THS_PER&nace_r2=HTC) 2025 | 265 | 36 | 男女合计，高技术制造及知识密集型高技术服务业就业，千人。未定位企业或厂区 |
| 数字通信统计 | [Eurostat isoc_r_iacc_h](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_r_iacc_h?lang=en&time=2025) 2025 | 207 | 32 | 家中可上网的家庭占比，%。不说明通信线路、带宽及设施位置 |
| 土地利用统计 | [Eurostat lan_use_ovw](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lan_use_ovw?lang=en&time=2022&unit=KM2) 2022 | 234 | 28 | 3,730 项有值面积，km²。含农业、林业、采矿、工业、能源及其他用途。分组及合计存在重叠，不得相加 |
| 双边货物贸易 | [International Monetary Fund, International Trade in Goods (by partner country)](https://data.imf.org/Datasets/IMTS) 2025 | 204 | 204 个目的地 | 出口方 204 个，24,114 条有金额关系。仅货物出口 FOB，未计服务、运输线路或镜像进口 |

## 口径与可追溯性

欧洲统计局三份响应仅取 NUTS 2 及同级统计区的有值单元，排除国家、一级分区和跨国汇总。保留来源地区名及代码，FI20 对应奥兰群岛，FRY1 至 FRY4 分别对应瓜德罗普、马提尼克、法属圭亚那与留尼汪。各年按表内地区标识读取，不假设不同时间或调查的分区边界相同。状态 u 表示可靠性低，d 表示定义有别，du 兼有二者。土地记录的“用途面积”按原代码存放面积与标记，未列出的用途没有已采纳数值。未引入统计区域面、遥感分类栅格和地块边界。

[IMF SDMX 原始查询](https://api.imf.org/external/sdmx/2.1/data/IMF.STA,IMTS/.XG_FOB_USD..A?startPeriod=2025&endPeriod=2025)返回 34,520 个序列，其中 699 个没有年度观测。仅保留出口方和目的地均在项目实体表内的 24,268 个年度观测，按目的地分组。数据集 2026 年 12 月 4 日发布，年度观测期为 2025 年。指标 XG_FOB_USD，原表 UNIT=USD，SCALE=6，DERIVATION_TYPE=M。原样保留 OBS_VALUE 十进制字符串，未额外乘除或舍入金额。来源标记 e 未另行转译，未标记也不推断为审定数。两个方向分别保留，归属出口方的统计序列可能含估计，不保证为该方直接申报。

例如 topic:exports:CAN 对象的“出口方明细”中 USA 对应 ["336518346659", null]。首项为原始金额，第二项为原始状态。关系 trade:USA:CAN:2025 的 country 为出口方，host 为目的地，object_id 指向该目的地的统计对象。另有 154 个配对只有状态，没有金额，保留为 [null, "e"]，不产生金额关系。没有年度观测的序列不补零。按目的地筛选可查该地全部已采纳出口方，按关系 ID 搜索可区分方向。关系集合只含项目范围内的配对，不能当作该地的贸易总额。

## 许可与证据

- European Commission, Eurostat，以上三表 © European Union，版本更新时间分别为 2026-12-10、2026-06-25 和 2025-07-25。本项目摘编、翻译字段并按地区重组，整理责任由本项目承担，Eurostat 不对整理结果负责。有歧义以原始数据为准。参照 [Eurostat 版权说明](https://ec.europa.eu/eurostat/help/copyright-notice)，商业使用另核涉及地区和第三方限制。
- © International Monetary Fund，IMTS，2026-12-15 获取。按经济体范围筛选并重组为上述统计对象与关系。遵守 [IMF 统计数据特别条款及一般限制](https://www.imf.org/en/about/copyright-and-terms)。后续批量获取和商业复用须另核许可。IMF 响应推荐的引用地址为 https://data.imf.org/en/datasets/IMF.STA:IMTS ，本次命令行直接访问该展示页返回 403，统计 API 已成功获取。保留推荐引用地址和实际数据请求地址。
- 本次仅本地研究，未独立核准再分发。原件在 D:/map-platform-work/v13/topics，文件名依上表顺序为 technology、digital2、land2022、exports。原件不进入站点。完整 URL 与 SHA256 在 src/jingweizhi/geography/map_topics_v13.py 的 SOURCES，构建后的索引另存 topicSources。日常集成只读正式输入，不请求上游。

## 本地复验

使用 v12 的正式专题输入或按 [v12 复演说明](MAP_TOPICS_V12.md) 生成的同摘要文件为基线。离线重放仅用 Python 标准库。

~~~powershell
$d = 'D:/map-platform-work/v13/topics'
$base = 'D:/map-platform-work/v12/final'
$file = Join-Path $d ([guid]::NewGuid().ToString('N') + '.json')
python -X utf8 -m src.jingweizhi.geography.map_topics_v13 "$base/unpack/source/data/curated/map-topics.json" "$base/site" $d $file
Get-FileHash $file,data/curated/map-topics.json
python -X utf8 -m unittest tests.unit.test_topics_v13 tests.unit.test_map_topics tests.unit.test_map_platform tests.unit.test_map_relations -q
~~~

本次重放摘要与正式输入一致，SHA256 为 19aec9fbca0c2bedbda8ac9338bba13c79a64d63815d105ad85d61b996d0d084。24 项针对性单元测试通过。剔除新增四类后，规范化数据与 v12 原输入逐字节相同。另以独立 XML DOM 和 JSON-stat 维度笛卡尔积枚举，逐值逐标记核对 24,268 个贸易配对和 4,202 个地区统计值。核对脚本与结果在上述本地证据目录的 independent.py 和 independent.json。该核验未独立审计上游调查方法、统计估计和实际发布授权，整站回归及容量见对应交付记录。
