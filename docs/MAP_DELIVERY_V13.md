# 地图 v13 本地研究版

完整解压 offline.zip 后打开 START.html，在线底图默认关闭。保持原页面布局。可从专题预设进入科技产业、数字通信、基础地理或对外联系。按地区和记录年份筛选，选择“无坐标”可查新增统计对象，导出 CSV 的 properties 保留地区编码、单位与原标记。双边统计按目的地查找，关系按出口方到目的地方向列示。恢复二维地图原筛选可返回原查询。

## 构建与复验

第二阶段起，`manage.py serve`、容量测试与渲染矩阵共用本地 HTTP/1.1 预览服务，允许浏览器复用连接。容量与矩阵报告用 `httpProtocol` 标记协议。原交付批次使用 HTTP/1.0，跨批次对照应分别标注传输方式。文件模式、测试数据、场景、计时范围和预算保持不变。本机测试不代表公网或真机性能。

沿用 [v12 交付说明](MAP_DELIVERY_V12.md) 的四包结构和环境。新锁 config/releases/map-platform-inputs-20261215-v6.json 的 SHA256 为 25916f40cc0373a93aba1f33569f2d0dcbac4f621d376b82201f3532bbb2f44d。25 项输入中身份与专题两项变化。基础取自 v12 已两次由锁定原件复现的冻结站，清单 SHA256 为 0909441bc321e5822c11b0ef27bd884c37b7ba39d8492849f4b8a7725a20980c。其数据库结构和 61 表逐行值、类型与 v11 集成得到的 v12 相同。保留各版独立目录，回退时直接打开旧站。

~~~powershell
$env:PYTHONPATH = "$PWD/.deps"
$batch = "D:/map-platform-work/v13/" + [guid]::NewGuid().ToString('N')
$site = "$batch/site"
python -X utf8 manage.py integrate --base D:/map-platform-work/v12/frozen/site --output $site
python -X utf8 manage.py check $site
python -X utf8 manage.py test --node --site $site --browser
python -X utf8 manage.py map-inventory --site $site --output "$batch/inventory"
python -X utf8 -m src.jingweizhi.geography.map_identity_audit --site $site --output "$batch/identities" --evidence D:/map-platform-work/v13/identity --details D:/map-platform-work/v12/data
python -X utf8 manage.py map-benchmark --site $site --output "$batch/bench"
python -X utf8 package.py --site $site --output "$batch/release" --archives-only
python -X utf8 manage.py test --site $site --archives "$batch/release" --unpack "$batch/unpack"
~~~

每条命令单独检查退出状态。按 [许可清单](MAP_LICENSE_V13.md) 另做来源比对，证据路径追加 D:/map-platform-work/v13/topics 和 D:/map-platform-work/v13/identity。发行检查 --require-release 将拒绝本地未核准站。真实手机暂缓，性能预算保留原值独立报告。模拟结果不代表实际手机。联网服务测试另行执行，见 v12 维护步骤。

完整工作树另可运行 python -X utf8 manage.py rebuild --raw-dir evidence --output "$batch/rebuilt"。该命令复核 2,704 份锁定原件并使用正式采纳输入，人工裁决与历史采集仍以各自登记为准。缓存还原先建根和子目录再启动并行任务，逐项保留边界检查和摘要核对。source.zip 的组装使用已校验快照，在其解压目录执行 python -S -X utf8 manage.py assemble --output assembled。受限原件、真实服务访问和公开分发许可均不随包提供。

新增来源与未覆盖范围见 [v13 覆盖说明](MAP_COVERAGE_V13.md)。正式测试、独立重放、包校验值、性能数据和已知问题随批次单独保存，不修改已验站点。
