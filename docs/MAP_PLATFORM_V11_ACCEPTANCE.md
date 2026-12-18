# 经纬志综合地图 v11 本地验收记录

2026 年 12 月 14 日。当前可直接打开 [本地候选](../work/map-platform-final-v11/index.html)。开发和验收依据为 [综合地图开发计划](MAP_PLATFORM_DEVELOPMENT_PLAN.md)。以下记录独立于交付包保存，避免把打包之后才得到的结果写回受检文件。

## 任务恢复与本轮范围

已核对归档会话 `01a273c1-d584-74f2-a943-57bb81acfc97`、AGENTS.md、实施记录、工作树、v5 和 D 盘的 v6。中断时 v6 已完成构建，后续验证仍待完成。既有地图、计算、目录、国家专题和地球继续沿用，旧候选未覆盖。v6 至 v9 各步证据见 [前次验收记录](MAP_PLATFORM_V9_ACCEPTANCE.md)，源码与约定见 [实施记录](MAP_PLATFORM_IMPLEMENTATION.md)。

地图应支持从全球下钻到国家、地区、城市与对象。保留人口、经济、工业、科技、军事、能源资源、农业、基础设施，以及自然地理、气候、环境、行政区划与国际关系。军事四类沿用国家概况、公开固定设施、国防工业和国际关系的分类范围。本轮未扩展该项资料。保留原实体范围，不从旧资料推断实时状态，不设置综合评分。产品以中文和断网可用为基础，网络增强由用户开启。二维用于查询与分析，地球、国家档案、目录共享事实和来源。城市级表达是原定目标，仍需补充细节。

| 批次 | 已完成的增量与验收依据 |
| --- | --- |
| v6 | 核实已有产物。修正把 WRI 停更年份当成观测期、用当前分页按钮数判断导出总数的测试前提。保留真实数据检验，组合筛选的全命中样本单独模拟 |
| v7 | 增加图层别名及来源查找、分片范围、体积、精度与日期分布、分批加载和取消，跨页可恢复原筛选。分片与索引超过 256 MiB |
| v8 | 稀疏存储空字段，读取时恢复语义，逐对象和关系比对。增加四包校验、隔离重装和解压后浏览器复验 |
| v9、v10 | 修复移动提示覆盖按钮、密集标签与标记及控件相撞，保留多宽度回归。密集区不同图层的点和聚合符号仍可能相互遮挡 |
| v11 | 补充地点类型审核表、输入锁 v4、生产处理、文档及回归。复核 80 个曾被误当成城市级位置的对象 |

## 数据核验

[地点类型审核规则](MAP_CITY_DATA.md)使用 [GeoNames 国家或地区表](https://download.geonames.org/export/dump/countryInfo.txt) 的 geonameid 精确相交，单独保留其[许可和来源](https://download.geonames.org/export/dump/readme.txt)。27 条国家或地区记录和 53 条只给出这些 ID 的科研组织保留目录信息和稳定 ID，排除错误的城市级落点。其余 199,709 个对象与 v10 逐条相同，799 条关系相同。没有因同名而删除或合并对象。

独立扫描 1,336 个分片。共 199,824 条计数项，35 条只参与计数，199,789 个可查对象中 198,542 个有坐标、1,247 个无坐标。可定位的 19,837 条 ROR 关联地点不等于完整城市名录，139,392 个可定位科研组织多为城市概略位置。跨来源同一实体尚未完全归并。完整分类见 v11-coverage.csv，精度、国家、单位、来源和许可分布见 v11-coverage.json。

- 正式对象均缺明示的顶层状态。30,660 条能源设施 MW 观测仍缺明确观测期。日本无坐标筛选 257 条，叠加 2024-07-10 日期后 15 条，交通导出 271 条。HTTP 与断网文件模式一致。
- 全部 3,728 个港口对象可查。矩形 [138,34,142,37] 命中 18 个，仅读取 188 个分片中的 2 个。加载失败时阻断不完整导出，支持重试和取消。跨日期变更线、孔洞及多部件语义见 [选区验收](MAP_SCOPE_ACCEPTANCE.md)。
- v10 至 v11 共 62 个站点内容文件发生变化，908 个栅格相关文件相同。另核对三份来源哈希并重算 276 张高程切片和 630 张日本人口切片。有效像元分别为 1,309,743 和 361,997，值与缺失位置一致，没有空隙或重复。高程使用相同 Rasterio 重采样语义，未进行独立算法对照。
- [WorldPop 产品说明](https://hub.worldpop.org/geodata/summary?id=80031) 区分不同衍生来源的许可条件。日本格网的适用许可、上游来源和署名须在公开发行前核清。原件保留在本地证据目录。

## 实测与原门槛

完整工作树运行 79 项 Python 测试、38 项 Node 测试和 11 组浏览器流程，均通过。另执行 manage.py check，8 项既有测试通过，核验 2,792 个文件、249 个实体、48 份国家专题、23 个 GIS 图层与 2,490 项独立复算。676 个交付源码路径与构建暂存目录逐一相同，工作树前端与站点清单一致。在线增强的文件模式、成功、403、429、跨域拒绝、断网、取消和超时由浏览器拦截测试覆盖，未实际调用第三方瓦片服务。

Windows、Chromium 149.0.7827.55，ANGLE Intel Arc B390 D3D11。四组独立上下文加载全部 13 个对象层。整站 1,202,110,781 字节，分片加索引 265,968,368 字节，约 253.65 MiB。全部满足原容量预算。部分测试进程同时运行，数值为本机单次记录。

| 运行环境 | 首次内容绘制 ms | 全量加载 ms | 最慢筛选更新 ms | 已用 JS 堆 MiB |
| --- | ---: | ---: | ---: | ---: |
| HTTP 桌面 | 248 | 5,193 | 1,466 | 500.3 |
| HTTP 移动模拟 | 180 | 5,846 | 1,347 | 500.5 |
| 断网文件桌面 | 116 | 3,653 | 1,559 | 493.9 |
| 断网文件移动模拟 | 120 | 3,540 | 1,492 | 485.0 |
| 上限 | 5,000 | 15,000 | 2,000 | 768 |

**东京桌面 Canvas 点位原型首次绘制未达标。** 实测 44.9 ms，原上限 30 ms，重复中位数 15.5 ms。移动模拟首次 20.4 ms，重复中位数 16.1 ms。东京桌面 WebGL 点位重复中位数 2.7 ms。单独将 Canvas 设置为 willReadFrequently 的实验首次 24.5 ms，改变了上下文参数，不能替代原结果。继续保留生产 Canvas，尚未完成等画面的完整渲染对照。

断网生产页面启用全部对象层及公路、铁路、地形。东京、成都、日期变更线各在桌面和移动模拟下完成 60 次程序化视图更新。另以浏览器输入事件测试拖动 90 像素、滚轮和双指缩放，桌面倍率约 1.945，双指倍率 2.0。六种场景均保持对象计数，没有页面错误和外部请求。动画帧回调间隔中位数 13.3 ms，未测量屏幕呈现及手指到屏幕的完整延迟，不能据此承诺真机帧率。截图另见 v11-city-labels0.png 和 v11-city-labels1.png。

## 版本、交付包和复验

正式输入为 [v4 清单](../config/releases/map-platform-inputs-20261214-v4.json)，SHA256 为 `4fecfd5413c35a5929d8b42d67536c79b9e42534a0fcaa20ec19e2f23106f60e`。站点清单 SHA256 为 `adbdb87e25aaf4afbd53c3e544ff3bb1d7ecf8117073051046ad06c69f78f57c`。四包位于 D:/map-platform-work/map-platform-release-v11。按完整工作树、候选站点及发布目录清单，验证包内路径集合和逐项 SHA256。

| 文件 | 大小 MiB | 条目 | SHA256 |
| --- | ---: | ---: | --- |
| offline.zip | 195.6 | 2,810 | `86b54e389d3e88030aa71c6c92848c6afe93ed24833303a6e2ba8bcb30478169` |
| source.zip | 210.6 | 3,414 | `1ff1e2f518f533a4a7a050ac3f25367b33f90aa2cd68ec5c2e9841ef9af89b92` |
| code.zip | 15.2 | 677 | `16c667f35b1545d59f8b3291ddecd957e956d11385222294e5baeabd8019cb2f` |
| site.zip | 195.5 | 2,793 | `9fe78d0adacc6900233f2e44a48e2438f1a91614c14abf05ff1600ccce2a80c4` |

解压 offline.zip 后从 START.html 断网启动，未发现页面错误或外部请求。清空 PYTHONPATH 后在解压的 source.zip 内独立执行 assemble，2,792 个内容文件和清单与候选逐字节相同。使用解压的测试脚本对解压的站点重跑地图、栅格与观测、地球、扩展目录，四组通过。完整维护测试仍使用原工作树的依赖、历史归档和证据文件。早期 v9 仅含交付源码的暂存目录曾因缺少 pyproj、pycountry、原始港口资料及历史归档出现四项失败，未删除这些用例。

另在完整工作树使用 v10 作为基础快照与 v4 输入锁重新执行 integrate，输出至 D:/map-platform-work/map-platform-v11-replay。两个站点各自校验后逐条对比，2,792 个文件没有差异，清单哈希也一致。该结果证明本次正式输入集成可复现，尚未覆盖从所有上游原件重新生成基础快照。

在工作树根目录使用已准备依赖的 Python 3.12、Node 和本地 Chromium。验收输出目录应全新。可通过 MAP_BROWSER_EXECUTABLE 指定 Chromium 可执行文件。测试使用本地 HTTP 回环与离线文件，未进行公网部署。检查命令如下。

```powershell
$base = 'D:/map-platform-work'
$site = "$PWD/work/map-platform-final-v11"
$batch = Join-Path $base ("recheck-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $batch
python -X utf8 manage.py check $site
python -X utf8 manage.py test --node --site $site --browser
python -X utf8 manage.py test --site $site --archives "$base/map-platform-release-v11" --unpack "$batch/unpack"
python -X utf8 tests/integration/map_capacity_browser.py $site --output "$batch/capacity.json"
python -X utf8 tests/integration/map_performance_browser.py $site --output "$batch/render.json"
python -X utf8 manage.py integrate --base "$base/map-platform-final-v10" --inputs config/releases/map-platform-inputs-20261214-v4.json --output "$batch/rebuild"
Get-FileHash -LiteralPath "$site/SHA256SUMS.txt","$batch/rebuild/SHA256SUMS.txt"
```

需要回退时可直接打开 D:/map-platform-work/map-platform-final-v10/index.html，或将 v10 的 source.zip 解压到独立目录重新组装。该版仍含已知的 80 个位置问题。勿覆盖 v11 或其他历史目录。

## 尚未满足的原验收要求

各里程碑均保留原验收条件。当前结果仅供本地核验。

| 阶段 | 仍须完成 |
| --- | --- |
| M0 | 东京首次绘制预算，含底图、线面、栅格、中文、拾取的等画面渲染对照，真实手机和来源许可矩阵 |
| M1 | 跨来源去重与冲突复核、线面对象契约、缓存版本及迁移 |
| M2 | 离线城市底图细节、按缩放级别显示、图层统一管理、密集符号可辨性和真机交互 |
| M3 | 各领域来源和地区覆盖。人口格网仅日本，工业区及能源产区仍缺可查对象，军事四类资料的覆盖和时效不足 |
| M4 | 线面交叠与包含、极区和复杂边界独立对照、同步计算期间取消。仍拒绝环绕极点的输入 |
| M5 | 经授权的真实服务行为、更多专题和筛选状态的跨页面一致性 |
| M6 | 原件全量重建、真机、再分发条件和最终交付清单，线上部署另行授权 |

以上报告与验收脚本、覆盖表、截图和日志单列在本地验收附件中。不会修改已验收的源包和站点。
