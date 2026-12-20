# 经纬志

> **项目公告**
>
> 经纬志与世界资料库已拆分为两个独立项目。经纬志面向以国家为核心的实力阅读，只消费世界资料库发布的 v2 资料包。原公开线上站点已经关闭，代码和离线构建继续维护。

以八领域指标、国家档案、地图和设施目录组织的中文离线数据图集。项目从固定的 v2 资料包生成静态站点，主要维护者为 AI。

公开源码位于 https://github.com/chosenecho/jingweizhi 。本仓库不再维护公开线上站点，交付物为本地或自行部署的静态站点。

## 主要功能

- 按中文名、别名、外文名、国家代码、地区或地图找到国家。
- 查看国家概览、八领域详情、优势与弱项、历史变化和国内分布。
- 对照两个国家，查看指定年份或最近共同年份的数据。
- 使用世界地图和排名查看单个指标中的国际位置。
- 展开每项评价的数值、年份、计算口径、来源和限制。
- 离线打开页面并完成主要浏览流程。

## 文档入口

完整索引见 [docs/README.md](docs/README.md)。常用入口如下。

- [产品需求](docs/project/PRD-JINGWEIZHI.md)
- [产品架构](docs/project/ARCHITECTURE-JINGWEIZHI.md)
- [开发计划](docs/project/DEVELOPMENT-PLAN-JINGWEIZHI.md)
- [代码架构](docs/architecture.md)
- [维护与验证](docs/workflows/maintenance.md)
- [研究方法与数据字典](METHOD.md)
- [国家专题数据接口](COUNTRY_SPEC.md)

## 构建与验证

Python 3.12 标准库即可构建和检查。输入为世界资料库发布的 v2 包目录和由可信发布方提供的清单 SHA256，输出必须为新目录。

~~~powershell
python -B -X utf8 manage.py build --package $package --sha256 $digest --output dist/preview-new
python -B -X utf8 manage.py check dist/preview-new
python -B -X utf8 manage.py test --node
python -B -X utf8 manage.py test --site dist/preview-new --browser
python -B -X utf8 manage.py serve dist/preview-new --port 8765
~~~

资料采集、统计计算、专题、空间处理、来源审核和资料包导出都在独立的[世界资料库](https://github.com/chosenecho/world-library)。本仓库不读取它的工作目录或原件。

## 数据范围

缺失值保留缺失，国家与地区分开处理。沿用现有未单列中国大陆及港澳台条目的范围。排名数值大小不表示优劣，最新观测年份可能不同。各来源保留原许可和限制，军事实体仅收录已有公开目录范围，遥感水体候选仍未校准。

自有代码采用 [MIT](LICENSE)，第三方资料保留各自权利与署名要求。
