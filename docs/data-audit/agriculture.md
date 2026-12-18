# 农业资料审查

2026-12-16 完成 57 个资产的哈希复算，全部与采集登记一致。逐资产审查深度、来源链接和限制记录在 agriculture-review.jsonl。本次未发布，没有将整批资料标为许可已核实。

## 已采用的下载模块

采用 World Bank WDI 的 AG.LND.CROP.ZS 永久作物用地占土地面积比例，固定 2024 年。原始来源为 FAO。指标包括可可、咖啡、橡胶、果树、坚果和葡萄等长期作物，不包括木材用林地。不能与全部农业用地或可耕地比例混用。

[官方指标页](https://data.worldbank.org/indicator/AG.LND.CROP.ZS) 明列 FAO 来源和 CC BY 4.0，本次通过官方页面搜索结果核对。通用条款见 [World Bank licensing](https://datacatalog.worldbank.org/public-licenses)。原始包内 Metadata_Indicator 同时保留定义和来源机构。

正式输入为 data/curated/pilot-cropland.json，读取模块为 src/jingweizhi/sources/cropland_release.py，输出名为 pilot-cropland.csv。主控负责 integrate 和资料页接线。模块 build(output) 返回 194，并逐次校验本地原件哈希和每个筛选值。其数据不自动加入八领域排名，也不替换现有指标。

实体范围使用 COUNTRIES 的 194 个比较实体，与 enrolled 的 48 个国家档案范围分别管理。CHN、HKG、MAC、TWN 和区域汇总不会导出。188 个实体有有效观测，FSM、ISL、LIE、MCO、NIC 的原始值为空，VAT 在原表中无行。六项均保留空值，其中 VAT 单列 entity_absent。WDI 原 CSV 没有逐观测 flag，JSON 使用 null，CSV 留空，不伪造 FAOSTAT 标记。

## 分组和剩余限制

| 组 | 数量 | 已完成 | 尚待处理 |
| --- | --- | --- | --- |
| World Bank | 23 | CSV 表头、全部年份有效覆盖、包内定义和来源机构 | 除已采用指标外，逐指标官网许可及第三方例外尚待核实 |
| FAOSTAT | 24 | 主 CSV 表头与成员列表 | 大部分未逐值、逐 flag、逐项核对特殊许可 |
| FishStat | 8 | 容器成员和国家码映射 | 物种、海区、总计去重与第三方元数据 |
| 采集说明 | 2 | 来源线索阅读 | 不能作为独立官方授权依据 |

FAOSTAT 的 [数据库条款](https://www.fao.org/contact-us/terms/db-terms-of-use/en/) 默认 CC BY 4.0，具体元数据与第三方例外继续核查。FishStat 的全球产量 CSV 可读取，FWS 食品平衡容器保留本地，尚未开展完整解析。

## 土地利用冲突

FAOSTAT Inputs_LandUse 原表筛选 Item 6610、Element 5110、2024 年和 1000 ha，换算 km2 乘以 10，191 个实体有效。标记为 A 的官方值有 57 项，I 的接收机构插补值有 131 项，X 的外部机构值有 3 项，缺 NIC、MCO、VAT。与 WDI AG.LND.AGRI.K2 逐项对比，190 项在绝对误差 0.00001 km2 内一致，阿根廷存在差异。

| 来源 | 阿根廷 2024 农业用地 km2 |
| --- | ---: |
| WDI | 807990.47 |
| FAOSTAT | 1254236.702 |

应核查修订版本，暂不采用该指标覆盖正式值。原件完整哈希见逐资产 JSONL。

拖拉机两个 DS57 包各有 293 行，但只有 286 个不同代码，最新有效年为 2009，覆盖仅 10 个比较实体。农业原材料贸易两个指标 2025 年各覆盖 97 个，2023 年各覆盖 156 个，仍需审查 UN Comtrade 具体授权。其余候选均保留在本地审核状态。

## 验证

运行 python -X utf8 -m unittest tests.unit.test_cropland_release -v，2 个测试通过。测试逐值与原 ZIP 对照，并检查所有缺失、范围排除、许可、哈希、flag，拒绝篡改值、范围及来源声明。本次没有执行线上发布或浏览器集成验收，集成与资料页验证由主控完成。实际运行时模型无法确认，guard effective 保持 null。
