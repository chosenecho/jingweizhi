# 经纬志第二阶段验收报告

2026-12-15 按 [路线图](ROADMAP.md) 验收。**本地研究版四项通过，公开发行仍被拦截。** 本轮验证 Windows 桌面浏览器、移动模拟和本地离线交付。未重跑全量原件采集重建、真实手机或公网部署。

## 使用与恢复

本机验收目录为 `work/phase2-final-1215/`。下列批次文件均相对此目录。直接打开 `unpack-retry/offline/START.html` 可进入已验版。复制到另一台电脑时请完整解压离线包。原研究数据的使用范围保持不变。

| 交付物 | 成员 | 作用 |
| --- | ---: | --- |
| release/offline.zip | 4,507 | 含 START.html、站点、说明和署名 |
| release/site.zip | 4,472 | 独立静态站点及清单，从 index.html 进入 |
| release/code.zip | 744 | 生成器、前端、配置、数据、测试和文档，单独组装需另配快照 |
| release/source.zip | 5,157 | 带快照的源码。完整解压后在根目录执行 `python -S -X utf8 manage.py assemble --output assembled`，输出须用新目录 |

四包的完整 SHA256 见 `release/SHA256SUMS.txt`，该清单摘要为 `8a174fa6c978932de8a25cd265f1e780eec886d5df9473c886848740756aeaeb`。站点清单摘要为 `2851e5768267bd52ed7186e1b8a712e54296e856c2e6e82a5a0e36d3756fe4cf`。本机专用归档 `../phase2-1215/local-only.bundle` 的标签 `phase2-candidate` 指向 `4b80ca114a008fae86c20f0f126ec982caebf5b3`。已在独立裸仓库用 `git -c core.autocrlf=false archive` 核验全部 743 份正式文件。主仓库 HEAD 为 `fd2cb58`，本次未向远程仓库推送。

## 验收结果

| 范围 | 实测结果 | 证据 |
| --- | --- | --- |
| 可恢复版本 | 原版冻结恢复通过。新四包共 14,880 个成员通过路径、CRC 和 SHA256 检查。独立脚本核对 2,704 份原件摘要，只保留 6 份路径与内容均符合基线的运行库及许可文本。解压后断网启动无外部请求。清空 PYTHONPATH 后从源码组装，4,471 份内容文件及清单与候选逐字节一致。 | `../phase2-recovery/verified/result.json`、`independent.json`、`unpack-retry.log` |
| 关系检索 | 搜索 `trade:USA:` 的 201 条关系按 100、100、1 分页。逐项比对顺序、ID、来源，验证键盘翻页、边界、空结果、查询重置、精确搜索、导出及跨页恢复。HTTP 和 file 两种模式均通过。 | `front.log`、`browser.log`、`unpack-retry.log` |
| 指标追溯 | 246 项均关联到已核对的 12 份原件。直接摘要匹配仍为 0/246。201 项有说明链接，246 项有条款链接。缺件、错误摘要、错误关联和回执冲突均有反例。按旧版相同的 42 个证据路径复验，未核准内容被拒，退出码 1 符合预期。 | `gate/summary.json`、`gate-run.json`、`data.log` |
| 性能 | 同一候选的 12 组渲染、4 组容量及 2 组生产点位测试通过。本机 Chromium 149 下 HTTP/1.1 全量 6.73–7.52 秒，file 全量 4.16–4.69 秒。最慢更新 1.12 秒。东京桌面点位首次绘制 18.40 毫秒，移动模拟 12.70 毫秒。全量、更新和绘制预算分别为 15 秒、2 秒和 30 毫秒。 | `../phase2-1215/matrix.json`、`../phase2-1215/capacity.json`、`../phase2-1215/optimized.json` |

完整检查覆盖 48 份国家档案、249 个实体、2,490 项独立复算、131 项 Python 测试、58 项 Node 测试及 18 组浏览器流程。解压后另重放 12 组地图流程。性能数据来自第一批候选，已重新核对源码、站点、数据和报告摘要。历史原型单独复跑，桌面东京和换日线首次 Canvas 绘制分别为 217.60 和 125.90 毫秒，移动模拟东京投影中位数为 225.10 毫秒，均超标。详见 `original.json`。历史原型不用于交付站点，不将包含原型的综合基准记为全绿。

## 中断与重试

第一次在解压版第 4 组地图流程启动时，Windows 子进程以 `0xC0000142` 退出，未确认根因。原始日志 `unpack.log` 保留。恢复后重新登记任务、核对候选和正式源码，在 `unpack-retry/` 新目录从头执行整套解包验收，12 组全部通过。目录 HTTP 测试日志也记录到连接中止，相关功能断言、重试和导出比对通过。旧任务租约已到期，最终核验使用新登记。

命令、耗时和退出码见 `runs.jsonl`。从项目根目录运行 `python -I -B -S -X utf8 work/phase2-final-1215/verify_final.py` 可复核本机整批证据，汇总见 `acceptance.json`。独立验包命令为 `python -I -B -S work/phase2-package-review/check.py --release work/phase2-final-1215/release`。重复构建或打包时另选目录。

## 使用限制及第三阶段优先项

1. 比较页支持 197 项，和全球指标的 246 项重合 126 项。在旧版和候选版从美国档案携带森林面积占比 `AG.LND.FRST.ZS` 和 2021 年进入比较页，页面及 CSV 都切换成总人口。使用时请核实指标和单位。优先保留请求并明确提示不支持，避免自动替换。实测记录见 `comparison.json`。
2. 9 条全球有值观测在比较页被排除。帕劳 4 条、索马里 1 条含机构或调查名 Budget，印度 4 条含推算说明。应分别裁定，统一生成器、排名和比较页的处理，并标明缺失原因。见 `../phase2-front-review/report.md`。
3. 4,834 条历史来源登记中 3,649 条匹配，451 条未登记摘要，734 条未在已核范围找到匹配字节。ITF 24 项、Eurostat 21 项缺独立说明链接。见 `../phase2-data-review/report.md`。原件匹配不代表获得发行许可。
