# 经纬志

以八领域指标、国家档案和设施目录组织的中文离线数据图集。研究专题、来源说明及原有地理页面继续保留。主要维护者为 AI。

线上访问 https://chosenecho.dpdns.org ，公开源码 https://github.com/chosenecho/jingweizhi 。

## 国家入口

打开站点 index.html，按中文名、别名、外文名或代码搜索国家，也可以选择地区或点击地图。进入国家档案后，从章节目录选择领域，再切换国家可继续查看相同领域。完整地图保留在 world.html，旧地图查询链接仍可使用。

浏览器回归入口为 python -B -X utf8 manage.py test --site dist/m4-reviewed --browser --node。可通过 --executable 指定本机 Chromium 可执行文件。测试使用离线文件和本地 HTTP 两种方式，首页导航另测 320 和 1366 像素宽度。

## 当前入口

本仓库负责国家档案、比较与地图前端、离线组装、站点校验和发布。资料采集、统计计算、专题、空间处理和资料包导出归独立的世界资料库。旧构建说明仅供追溯。

- [拆分与验收记录](docs/project/INDEPENDENT-BUILD.md)
- [架构](docs/architecture.md)与[维护流程](docs/workflows/maintenance.md)
- [经纬志产品需求](docs/project/PRD-JINGWEIZHI.md)
- [数据方法](METHOD.md)与[部署说明](docs/CLOUDFLARE_DEPLOYMENT.md)

## 本地开发

Python 3.12 标准库即可构建和检查。使用世界资料库发布的 v2 包目录和对应清单摘要，输出必须为新目录。

~~~powershell
python -B -X utf8 manage.py build --package $package --sha256 $digest --output dist/preview-new
python -B -X utf8 manage.py check dist/preview-new
python -B -X utf8 manage.py serve dist/preview-new --port 8765
~~~

## 数据范围

缺失值保留缺失，国家与地区分开处理。沿用现有未单列中国大陆及港澳台条目的范围。排名数值大小不表示优劣，最新观测年份可能不同。各来源保留原许可和限制，军事实体仅收录已有公开目录范围，遥感水体候选仍未校准。

具体覆盖由生成站点资料库、指标审计和交付报告提供。旧版计数、离线包说明及阶段记录保存在 [历史 README](docs/history/README-before-refactor.md)。

自有代码采用 [MIT](LICENSE)，第三方资料保留各自权利与署名要求。

## M4 国家阅读与核查

本机新版位于 dist/m4-reviewed/index.html。国家概览可展开依据、查阅八领域详情、对照历年数据和跳转国内地图。compare.html 支持双国最近共同年份及指定年份，rankings.html 可切换排名范围。国家间不计算总分或等级。

构建期间 web/profile/assessment.py 从已校验的资料包生成 profile-findings.js。研发投入的方向判断受双指标、同年样本与审核摘要约束，依据变更后需重新核对。制造业分别说明规模、占比及连续年份变化。自建模型读数保留供核查，默认排名按排除后的样本重新计算。原始索引不改写。

~~~powershell
python -B -X utf8 manage.py test --node --site dist/m4-reviewed --browser
~~~
