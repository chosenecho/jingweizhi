# 港口坐标采集记录

正式数据 `data/curated/map-ports.json` 为现有港口目录中可逐条核验的 WGS84 概略点，不扩展设施目录。来源为 Esri 镜像的 NGA World Port Index。Esri 项目元数据将数据标记为 Public Domain，并注明来源为 NGA。该镜像免责声明说明其内容不代表美国政府批准、授权或背书，且精度和使用风险由使用者承担。港口点不适用于航行或精确设施定位。项目服务名为 `WPI_Ports2017`，实际内容年份尚未核实。

下载响应和原始项目元数据保存在 `research/expansion/port_coordinates/`，其中 `item.raw` 为许可原件。每页保留请求 URL、SHA256 和偏移量。范围为全球 3,807 条点要素，按 OBJECTID 排序，每页最多 1,000 条，几何请求 `outSR=4326`。导入器逐条以 WPI 编号和 OBJECTID 生成的稳定 ID 与现有目录交叉，并要求港名和国家名称一致。服务返回但目录中没有的 79 条记录不会引入。当前 3,728 条目录港口全部匹配，冲突、缺失和无效坐标均为零。

ArcGIS 项目元数据原件 SHA256 为 `984c3e67aa244dc13da36c4c33788e64dce7489de0ff2177706107e2f2d07fa9`，声明 Public Domain。原始页面使用 `OBJECTID,World_Port_Index_Number,Main_Port_Name,Country_Code` 字段，未保存其他属性。

从项目根目录复现数据文件：

```powershell
python -X utf8 -m src.jingweizhi.map_ports --retrieved 2026-12-14 --output data/curated/map-ports.json
python -X utf8 -m unittest tests.unit.test_map_ports
```

重新采集时先保存项目元数据及同一查询条件下的所有分页原件，并更新检索日期。导入器对项目许可元数据哈希有显式核验，来源变化时需人工复审许可后再更新。
