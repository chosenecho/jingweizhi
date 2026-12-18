# v12 地图专题与来源复核

正式输入为 [来源配置](../config/map-topics.json) 和 [专题记录](../data/curated/map-topics.json)。本次增加 15,092 条可查对象和 17 条既有机构的专题标签。数量指收录对象。同一行政区的五项专题统计共用分区几何，不能相加作为行政区数量。记录和空间查询均沿用现有实体范围。筛选、导出和跨页检索共用设施分片的 ID。

## 增量范围

|批次与图层|有位置 / 总数|来源、年份和限制|
|---|---:|---|
|A 航道区段|5,451 / 5,454|[美国 USACE、USDOT BTS 的 NTAD](https://catalog.data.gov/dataset/national-waterway-network-lines) 服务数据最后编辑于 2025-09-30。6,859 个唯一 KEY_ID 中选择 NON_US 为空格且州或地区匹配既有实体的记录，排除不明及未收录地区。涉及 USA、PRI、VIR、GUM、MNP。部分是开放水域示意路径。DATE_MOD 保留历史原码，不能推定现时通航。简化容差 0.0003°，3 条原始几何为空。不可导航|
|B 矿产开采点|5,032 / 5,050|[MSHA Mines](https://arlweb.msha.gov/OpenGovernmentData/OGIMSHA.asp) 文件时间 2026-12-11。登记为 Active、非移动的露天及地下矿山。覆盖 USA、PRI、VIR、GUM、MNP、ASM。5 条缺经度，13 条与地区明显不符，均保留无位置名录。未把状态登记日期作为产量年份|
|B 炼化设施|0 / 130|[美国 EIA-820 2026 年 1 月 1 日资料](https://www.eia.gov/petroleum/refinerycapacity/)，按公司、州、地点原文组合。124 条可运行常压原油蒸馏能力合计 18,160,493 桶/日历日，与 [EIA 表 1](https://www.eia.gov/petroleum/refinerycapacity/table1.pdf) 一致。另 6 厂未列该行，保留缺失。未采用预测值或根据地名推算点位|
|B 农业产区播种延面积|47 / 47|日本总务省统计局《第76回日本统计年鉴》8-7 表，2024 年 C11 至 C57，原资料为农林水产省作物统计。复种可重复计入，不能当作耕地物理面积|
|C 国防支出|0 / 30|[Eurostat](https://ec.europa.eu/eurostat/databrowser/view/gov_10a_exp/default/table?lang=en) 2026-10-21 版，2021 至 2025 年 EU/EFTA 30 个实体共 121 个观测，逐年保留原值和标记。一般政府国防支出占 GDP，非国防预算或兵力|
|D 金融机构|4,193 / 4,193|[FDIC BankFind](https://catalog.data.gov/dataset/fdic-institutions-name-and-location) 2026-12-11 索引全部 ACTIVE:1 条目，以 CERT 识别，覆盖 USA、PRI、VIR、GUM、FSM。仅用机构名称和登记位置，不推断分行网络或城市金融等级|
|D 地区经济、金融存款、气候年度统计、土地利用森林占比|每层 47 / 47|日本总务省统计局 2026 年版《统计看都道府县》第 2、3 表。分别使用 2021 年人均县民所得、2024 年人均国内银行存款、2024 年气温与降水、2019 年森林占比。气候为单年统计，不代表多年常值|

日本五层由都道府县代码精确关联 Natural Earth 既有行政区。统计边界与简化轮廓有差异，地图锚点仅作显示，不能定位到农田、林地、银行或观测站。人均、占比和气候统计仅作为属性，不可相加。MSHA 和 FDIC 坐标通过原 country_map 加 0.15° 缓冲做粗差检查，不吸附、不纠正符号，不据此宣称位置准确。

## 查阅与缺口

在“科研组织”中筛选美国，检索“金融中心专题”查看 [12 家地区储备银行](https://www.stlouisfed.org/in-plain-english/the-feds-regional-structure)，检索“联邦院校”查看 [5 所联邦服务院校](https://scaliseforms.house.gov/constituent-services/faqs.htm)。两组均按官方完整名单、机构名和 ROR ID 复核，保留城市级概略位置及原分类。未另生成总部地点或院校坐标。服务院校包括商船学院，不能一概视为国防部院校。

军事四类浏览器检查分别覆盖国家支出、既有固定设施及联邦院校、企业和生产设施区分、成员与使用关系及拟议公告。原有 799 条关系保持不变。历史关系不表示当前部署、实际交付、实时运营或所有权。仍缺专门训练场目录、全球公开兵力和军种结构、广泛国防工业及实际军贸交付资料。未纳入受限 SIPRI 原件。

数字通信、科技产业、水资源和对外联系预设复用现有 WDI 指标。IT.NET.BBND.P2 覆盖 205 个实体，NV.MNF.TECH.ZS.UN 覆盖 150 个，均为 2021 至 2024 年。ER.H2O.INTR.PC 覆盖 182 个，2021 至 2022 年。NE.TRD.GNFS.ZS 覆盖 180 个，2021 至 2025 年。以上统计按至少一年有观测，单位、来源、许可和逐年缺失沿用原指标。叠加城市、工业区或水系不代表这些对象有对应测量。既有日本交通与贸易页保留 2021 至 2025 年 1,125 行贸易伙伴资料。仍缺全球双边网络、通信线路、完整农业和土地利用空间分类、金融中心国际比较等。

## 许可与离线复验

美国联邦资料仅整理公开字段。NTAD 与 FDIC 上述目录页列明 Public Domain US。参见 [DOL 公有领域说明](https://beta.dol.gov/about/notices/website-content-and-publication-practices/public-domain-copyright-trademarks-patents) 与 [EIA 再利用说明](https://www.eia.gov/about/copyrights_reuse.php)，均不涵盖未获许可的第三方材料。日本年鉴按 [统计局 PDL1.0](https://www.stat.go.jp/info/riyou.html)，地区表按 [e-Stat 政府标准利用规约 2.0](https://www.e-stat.go.jp/terms-of-use)，本项目提取数值、翻译和关联几何。[Eurostat 再利用政策](https://ec.europa.eu/eurostat/help/copyright-notice) 的第三方和地域限制仍适用，未扩展至非 EU/EFTA/候选地区资料。名单页面仅摘取机构名称事实，未分发页面、图片或标识。正式来源元数据保留链接、版本、获取日和哈希。航道源总哈希取四页原件 SHA256 小写十六进制串依次拼接后再做 SHA256。本次仅本地核验。

原件目录 D:/map-platform-work/v12/domains。mines、ref、fdic、schools、fedbanks 分别保存配置中的原始响应。water0.json 至 water3.json 使用配置 water.url 追加 /query，参数 where=1%3D1、outFields=OBJECTID,ID,LINKNUM,LINKNAME,RIVERNAME,LINKTYPE,STATE,NON_US,KEY_ID,DATE_MOD、outSR=4326、orderByFields=OBJECTID、resultOffset 依次为 0、2000、4000、6000，resultRecordCount=2000，f=geojson。仅本地原件重放使用 openpyxl 和 Shapely。常规 integrate 与 validate 不访问网络或这些原件。换版需复核哈希、完整分页、复合主键、机构标识和统计口径，不应直接替换文件。

~~~powershell
$d = 'D:/map-platform-work/v12/domains'
$replay = Join-Path $d ([guid]::NewGuid().ToString('N') + '.json')
$env:PYTHONPATH = "$PWD/.deps"
python -X utf8 -m src.jingweizhi.geography.map_topics work/map-platform-final-v11 $d $replay
Get-FileHash $replay,data/curated/map-topics.json
python -X utf8 -m unittest tests.unit.test_map_topics tests.unit.test_map_platform tests.unit.test_map_relations tests.unit.test_map_data_v12 -q
python -X utf8 tests/integration/map_topics_browser.py "$d/site"
~~~

原件重放与正式输入逐字节一致，SHA256 为 876d7e0bec6e9e9c1ce7aaa96cde3a21200782ea81248d8392915a7c319d86a8。针对性单元测试 24 项通过。独立站的设施产物由预检站目录资料、实体表及正式输入生成，测试采用本机 Chromium 桌面 HTTP 和 390 像素宽断网文件上下文。测试只覆盖专题，不替代最终整站、全量性能、设备、许可或发布验收。

独立站两种上下文均通过，包含军事四类、专题详情、农业导出及五个预设指标。索引引用 2,217 个分片，连同索引共 241,218,081 字节，28 类 257,280 个对象中 255,880 个可定位。体积仅统计索引与其引用分片，不含试站中被替换的旧文件。
