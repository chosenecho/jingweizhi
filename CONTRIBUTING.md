# 参与维护

先阅读 [文档索引](docs/README.md)。产品行为以 [PRD](docs/project/PRD-JINGWEIZHI.md) 为准，当前代码边界见 [架构](docs/architecture.md)，构建和验收命令见 [维护流程](docs/workflows/maintenance.md)。

## 项目边界

本仓库负责资料包导入校验、国家与地图页面、比较和排名交互、离线组装与成品检查。资料采集、统计计算、专题、空间处理、来源审核和资料包导出由独立的[世界资料库](https://github.com/chosenecho/world-library)负责。

国家专题及原始数据处理不要直接写入本仓库。需要调整上游数据时，在世界资料库完成采集、验证、发布和摘要生成，再以新的 v2 资料包更新经纬志。

## 修改代码

- 页面源文件位于 web 的对应页面和 web/shared，公开资源名由 src/jingweizhi/common/assets.py 映射。
- 构建只接受固定摘要的完整 v2 资料包，不读取世界资料库工作树、旧站快照或历史候选目录。
- 新输出写入不存在的新目录。不得覆盖正在验收或使用的站点目录。
- 代码和计划版本使用 GitHub 管理。本仓库不建立本地版本库、备份、自动回退或公开部署流程。

## 数据语义

缺失、不适用、零值和估算分别处理。国家和地区的范围不能被新增资料自动扩大。排名只表示单个指标中的位置，不转换为综合国力总分或国家等级。来源和许可声明、估算标记、年份和限定条件必须随页面保留。

国家专题格式见 [COUNTRY_SPEC.md](COUNTRY_SPEC.md)，产品解释和评价规则见 [METHOD.md](METHOD.md) 与 PRD。

## 验证

~~~powershell
python -B -X utf8 manage.py build --package $package --sha256 $digest --output dist/preview-new
python -B -X utf8 manage.py check dist/preview-new
python -B -X utf8 manage.py test --node
python -B -X utf8 manage.py test --site dist/preview-new --browser
~~~

提交结果时写明实际运行的命令、结果和未验证范围。涉及前端布局或交互时，浏览器验收应在与改动相应的页面路径上完成。
