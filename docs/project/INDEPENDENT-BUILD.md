# 两项目独立构建与交付

世界资料库负责原件、审核、目录、统计处理、地图、专题和资料包。经纬志只接收固定摘要的 v2 资料包，自行组装国家图集。两个项目不读取对方工作树，也不保留旧站或历史候选作为构建输入。

## 世界资料库

本机代码位于 C:/WorkSpace/project/world-library，正式原件和目录位于 C:/WorkSpace/project/world-library-data。执行以下命令前，先在世界资料库目录安装 engine/requirements.txt 声明的依赖。工作目录与输出目录使用新路径。

~~~powershell
python -B -X utf8 build_library.py --store ../world-library-data --work ../world-library-data/rebuild-work --output ../world-library-data/releases/rebuild-v2
~~~

资料库使用来源锁、正式数据、国别记录及证据文件。统计补录、地图、栅格、专题与 CSV 均在资料库生成。baseline.csv 仅作为变化报告中的比较签名。构建不读取经纬志、旧站、旧 SQLite 或历史资料包。

## 经纬志

在经纬志仓库根目录运行。输入为固定摘要的当前资料包和项目源码。

~~~powershell
python -B -S manage.py build --package ../world-library-data/releases/independent-v2 --sha256 79192cd383d1b7727058a394ed21a9f509a383fbafae73a878778476f15790d9 --output dist/preview-new
python -B -S manage.py check dist/preview-new
python -B manage.py test --node
~~~

当前已验收站点为 dist/m4-reviewed。发布时只发布站点输出。使用方不读取世界资料库源码和原件，也不需要服务进程。

## 验收证据

- 世界资料库恢复 2,922 项输入，重新生成 2,704 份来源回执。跨来源比对 16 组序列的 15,166 个数值。日本专题复核 187,470 个地区单元格和 3,200 个国家原表单元格。评价独立核对 2,490 项。
- 当前资料选集包含 4,419 个文件，目录库包含 185,718 项读数。经纬志加载 71 个网页资源并组装站点。
- 离线 Chromium 冒烟检查覆盖首页、韩国档案、指标排名、韩美制造业对照及世界地图。后续 M4 国家阅读与核查见项目文档。

## 版本与清理

代码历史只使用 GitHub。本机不维护 activate/current/rollback 版本库、快照、备份或恢复演练。旧经纬志单体项目、历史候选、旧站、本地备份目录和临时日志已删除。当前世界资料库数据与 dist/m4-reviewed 是运行和验收材料，不是旧项目备份。
