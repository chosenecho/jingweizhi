# 经纬志地图 v12 本地交付与复验

## 打开和回退

完整解压 offline.zip，双击 START.html。首页选择专题，再按来源、年份、位置精度和区域筛选，点击对象查看来源。列表按页展示，CSV 包含全部匹配项。图面避让、聚合与线面概化不改变统计。底图、查询、人口与地形图层可断网使用。需要增强底图时再打开在线服务。移动端模拟结果不能证明真机触控、内存或耗电表现。

使用方法见 [图层和键盘](MAP_UI_V12.md)、[空间查询](MAP_GEOMETRY_V12.md)、[多视图与在线服务](MAP_VIEWS_V12.md)。查阅 [覆盖与缺口](MAP_COVERAGE_V12.md)、[来源与许可](MAP_LICENSE_V12.md)、[专题口径](MAP_TOPICS_V12.md)、[人口](MAP_POPULATION_V12.md)、[夜间灯光](MAP_NIGHT_V12.md) 和 [线面数据](MAP_DATA_V12.md) 后再解释查询结果。缺值与零分开，城市概略点不能代表设施地址，交叠区域不会按面积自动分摊对象总量。保留源数据的范围、日期、署名和许可限制。本地核验不授权再分发或上线。

旧版保留在 work/map-platform-final-v11，可直接打开 index.html。回退也可以单独解压 v11 的 offline.zip，或使用该版 source.zip 中配套的源码与 snapshot。勿混用不同版本的配置、脚本、数据分片或输入锁。旧版数据与性能问题见 [v11 验收记录](MAP_PLATFORM_V11_ACCEPTANCE.md)。

## 四包和证据

| 文件 | 内容与验证 |
| --- | --- |
| offline.zip | START.html、atlas 完整站点、使用说明、覆盖与许可文件。解压后从入口断网打开 |
| source.zip | code.zip 的文件及 snapshot 数据、数据清单，供标准库组装。未附 Python、浏览器、环境依赖、历史工作树或受限原件 |
| code.zip | 生成器、前端、正式数据与配置、历史锁、维护文档和测试，配套已验证基础站使用 |
| site.zip | 静态站点与 SHA256SUMS.txt。整包解压后可直接打开 index.html |

manage.py 的 MAP_DOCS 是前三包共享的地图文档清单。COVERAGE.md 是既有全站报告。地图逐片清单、性能原始结果、失败日志、最终包哈希与验收结论单独保存，避免事后改动受检文件。核验时将发布目录 SHA256SUMS.txt 与独立保留的可信摘要比对。

## 标准库组装

默认输入为 config/releases/map-platform-inputs-20261214-v5.json，SHA256 为 `559237b5c5eec5a3fff59307aab7d1de615e4befab712e1df5fa71087ef4c9b6`。共锁定 25 个正式数据与配置文件、42,427 个矢量和 5,451 条有几何的航道。夜间灯光输入为 2016 年灰度合成图，仅供显示。

在新解压的 source.zip 根目录使用 Windows CPython 3.12。下面的命令不用安装第三方库，输出目录必须不存在。

~~~powershell
$env:PYTHONPATH = ''
python -S -X utf8 manage.py assemble --output assembled
Get-FileHash assembled/SHA256SUMS.txt
~~~

组装先逐文件核对快照，重新复制前端，读取锁定的配置和正式数据。输入锁内的 geometry 由 Shapely 对正式矢量和专题航道逐条校验后生成。锁中顺序保存定位锚点与范围，摘要绑定几何、类型及结果。标准库核对输入 SHA256、结果摘要、范围和使用次数，重建地图索引及每个对象分片，与快照逐字节比较。栅格复用清单校验后的切片。完整 check、integrate 及原件重建仍使用几何库。来源可信的锁与快照是前提。

## 维护、验收与打包

验证期间为减少机械盘随机访问，单库不超过 192 MiB、没有活动日志且采用普通回滚模式时，优先核对快照哈希后将数据库顺序读入内存，使用只读查询重做相同检查。需预留约 500 MiB 额外内存。遇到内存不足、缺少 SQLite 反序列化接口、WAL 模式等情况沿用磁盘只读校验。

完整工作树使用 requirements.txt 中的依赖、Node、Playwright 和 Chromium。项目根目录执行，按实际路径设置浏览器。读写空间不足时将 TMP、TEMP 指向有足够空间的新目录。使用新的批次目录，保留所有失败日志，逐条核对退出码。改数据后用 lock-inputs --output 指定新版本路径，按需显式传入 --inputs，不覆盖历史锁。

~~~powershell
$env:PYTHONPATH = "$PWD/.deps"
$env:MAP_BROWSER_EXECUTABLE = "$HOME/AppData/Local/ms-playwright/chromium-1228/chrome-win64/chrome.exe"
$batch = "D:/map-platform-work/v12/" + [guid]::NewGuid().ToString('N')
New-Item -ItemType Directory -Path "$batch/tmp"
$env:TEMP = $env:TMP = "$batch/tmp"
$site = "$batch/site"
python -X utf8 manage.py --help
python -X utf8 manage.py integrate --base work/map-platform-final-v11 --output $site
python -X utf8 manage.py check $site
python -X utf8 manage.py test --node --site $site --browser
python -X utf8 manage.py map-inventory --site $site --output "$batch/inventory"
python -X utf8 manage.py map-benchmark --site $site --output "$batch/benchmarks"
~~~

浏览器套件保留既有站点、地图、在线拦截、地球、目录和栅格回归，并覆盖几何、图层、人口、跨视图和专题。map-benchmark 串行保留原始和优化点位、四组容量、十二组等画面对照。每个子项都必须有完整样本并通过自身门槛。任一失败仍继续其余项，最后返回失败，查看 summary.json 和各原始报告。方案与历史预检见 [渲染说明](MAP_RENDER_V12.md)。日常构建和测试不主动调用第三方地图。只有已获授权的在线复验才单独运行 `python -X utf8 manage.py map-service --site $site --live both`。

在同一冻结版本构建四包并复验。预检包保留预检标记，不能据此宣称原计划所有验收项通过。

~~~powershell
python -X utf8 package.py --site $site --output "$batch/release" --archives-only
python -X utf8 manage.py test --site $site --archives "$batch/release" --unpack "$batch/unpack"
Get-FileHash "$batch/release/*.zip","$site/SHA256SUMS.txt","$batch/unpack/assembled/SHA256SUMS.txt"
~~~

解包测试核对每个包的路径集合、逐项 SHA256 和解压后的站点，检查 START.html 断网运行，再清空 PYTHONPATH，以 python -S 从解压源码组装。站点内容和清单须与候选逐字节一致。最后在解压站点使用解压源码的地图浏览器测试。浏览器测试仍依赖维护环境。

## 原件重建边界

在完整工作树准备 sources.lock.json 对应原件后，可独立执行 `python -X utf8 manage.py rebuild --raw-dir evidence --output "$batch/raw"`。记录每个数据表、文件及哈希的差异，区分 SQLite 文件二进制与行内容。v11 基础库曾从 2,704 份锁定原件完成重建，61 张表行内容一致，三个文件有二进制差异。此结果仅适用于 v11 基础库。rebuild 仍读取正式采纳的派生输入，另按各来源说明重放转换器、比对派生输入哈希。缺原件、记录或许可时须单列，不将快照组装计作原件重建。
