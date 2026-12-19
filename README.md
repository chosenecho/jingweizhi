# 经纬志

以八领域指标、国家档案和设施目录组织的中文离线数据图集。研究专题、来源说明及原有地理页面继续保留。主要维护者为 AI。

线上访问 https://chosenecho.dpdns.org ，公开源码 https://github.com/chosenecho/jingweizhi 。

## 开发入口

- [当前状态（2026-12-19）](docs/project/CURRENT_STATUS.md)：先看这里；旧日期记录保留作历史。
- [2026 优先的年度数据缺口清单](docs/project/gaps/README.md)：2026 年最先，随后 2025–2021 年；逐项列出缺什么和可能来源。第一轮全矩阵见 [补数报告](docs/project/gaps/gapfill-20261219/REPORT.md)；新口径首轮见 [口径重评估](docs/project/gaps/applicable-20261219/REPORT.md)；二轮在新口径下冻结 137,524 格补至 **0.1542%**（去掉自建面板模型层为 4.8922%，原全矩阵仍为 55.38% 缺失，不能混用），见 [新口径二轮补数报告](docs/project/gaps/gapfill2-20261219/REPORT.md)。
- [AI 维护导航](AGENTS.md) 按任务找到约束和流程。
- [当前架构](docs/architecture.md) 说明正式输入、模块和生成产物。
- [综合地图平台开发计划](docs/MAP_PLATFORM_DEVELOPMENT_PLAN.md) 定义城市级多领域地图、军事四类、空间分析、离线与联网增强的实施阶段及验收。
- [维护流程](docs/workflows/maintenance.md) 提供构建、数据接入和测试命令。
- [重构进度](docs/REFACTOR_STATUS.md) 区分已验证工作与剩余迁移。
- [工程治理与性能改进计划](docs/ENGINEERING_GOVERNANCE_PLAN.md) 定义一次性性能、简化和正确性治理的范围与验收条件。
- [工程治理实施记录](docs/ENGINEERING_GOVERNANCE_RESULTS.md) 汇总本轮代码改进、历史缺陷审计、验证证据与剩余风险。
- [数据方法](METHOD.md) 与 [国家专题规范](COUNTRY_SPEC.md) 说明研究口径。
- [Cloudflare 部署](docs/CLOUDFLARE_DEPLOYMENT.md) 说明现有线上入口。

## 本地开发

使用 CPython 3.12，完整依赖见 requirements.txt。纯快照组装和结构测试使用 Python 标准库，浏览器测试需要 Playwright 及 Chromium。

```powershell
python -X utf8 manage.py --help
python -X utf8 manage.py test
python -X utf8 manage.py integrate --base work/organized-release --output dist/refactor-preview
python -X utf8 manage.py check dist/refactor-preview
python -X utf8 manage.py serve dist/refactor-preview --port 8765
```

集成命令需提供完整、带校验清单的基础快照。当前工作区保留的旧发布目录可作输入，也可显式换成其他经验证的快照。输出目录必须尚不存在。构建不会部署线上。

## 数据范围

缺失值保留缺失，国家与地区分开处理。沿用现有未单列中国大陆及港澳台条目的范围。排名数值大小不表示优劣，最新观测年份可能不同。各来源保留原许可和限制，军事实体仅收录已有公开目录范围，遥感水体候选仍未校准。

具体覆盖由生成站点资料库、指标审计和交付报告提供。旧版计数、离线包说明及阶段记录保存在 [历史 README](docs/history/README-before-refactor.md)。

自有代码采用 [MIT](LICENSE)，第三方资料保留各自权利与署名要求。
