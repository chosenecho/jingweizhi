# 重构实施状态

> 本文是 2026-12-14 重构阶段的记录；“工作区没有 Git”等表述只描述当时状态。当前仓库、成品、部署与许可状态见 [当前状态](project/CURRENT_STATUS.md)。

2026-12-14 完成当前重构阶段。主要目标为让新的 AI 会话能够从仓库导航定位实现、接入正式数据、修改页面并独立验证，无需读取历史聊天。

## 已完成

- Python 实现按职责迁入 src/jingweizhi，根脚本保留兼容入口，模块映射见 docs/modules.json。
- 正式输入集中在 data/curated，领域和指标归属集中在 config，以输入哈希锁记录采用版本。
- 构建编排、公共输出与路径工具归入对应模块，项目自有路径锚定源码根。主要生成入口接受显式输出，导入不再触发生成或创建采集缓存。
- web 按页面和共享资源分组，公开资源名保持兼容。脚本顺序记录在 docs/frontend-contracts.json。
- 目录按国家按需加载，支持离线、并发控制、失败重试及完整筛选导出。
- manage.py 提供 integrate、rebuild、check、test、inventory、history、lock-inputs 和 serve。交接演练通过 test --handoff-base 显式选择，普通快速测试不会执行长时演练。
- AGENTS.md、架构、维护流程、源码包清单和交接文档形成统一入口。
- 13 个未命中文本引用且可完整读取的普通历史构建目录归档至 archive/historical-builds，具体位置见 docs/history/artifact-index.json。有引用目录及交付链接保留原位，没有删除原始证据。

## 验证结果

- 28 项结构测试通过，覆盖清单、输入哈希、配置反例、兼容导入、路径、输出及导入副作用。
- 完整原始证据 rebuild 已成功结束，产物为 dist/refactor-raw-final。原件核验包含 2704 项证据来源、15579 个月度表格单元、15166 个跨源 API/bulk 观测、187470 个日本区域统计单元、3200 个国家统计原始单元和 2490 项评价独立核验。
- 最终原件重建站点的 check --browser 成功，包含文件校验、指标与评价、目录、日本专题和地图检查。
- 六组浏览器回归覆盖前端修复、指标流程、国家专题、目录、遥感及分片加载。快照集成版及最终原件重建版均通过，最终记录见 work/final-browser.log。
- 归档后从 612 个源码包文件复制的全新隔离目录成功集成。与 dist/refactor-complete 的 538 个发布文件及 SHA256SUMS.txt 共 539 个根文件逐字节一致。源码包包含前端契约、交接文档、归档索引和新测试。
- 最新快照集成产物为 dist/refactor-maintained，与基线共 539 个根文件哈希全部一致，记录见 work/final-parity.json。
- 交接演练仅在独立副本增加临时指标、修改页面、生成输入锁、构建和校验，恢复后与基线逐字节一致。
- 真实快照的国家与评价重放中，109 个文件逐字节一致，8 张数据库表逐行一致，数据库完整性及外键检查通过。

## 日志与恢复

全量重建见 work/completion-raw.log。最终检查见 work/final-check.log，结构测试见 work/final-unit.log，隔离构建见 work/final-isolated.log，交接入口复验见 work/final-handoff.log，浏览器回归见 work/final-browser.log，归档后引用审计见 work/final-history.json。

工作区没有 Git。本轮修改前备份在 work/completion-backup，前两批备份在 work/modules-backup 和 work/paths-backup。归档索引是实际移动记录，后续审计不会覆盖它。

## 明确保留的边界

部分地理与日本专题内部仍保留模块默认输出及缓存状态，尚未逐个改成无状态函数。正式入口与隔离全量重建已验证，不能据此宣称所有内部函数均无全局状态。

全部资料视图仍需加载所有目录分片，大国分片仍较大。历史引用扫描仅覆盖索引所述的本地文本范围，无法证明外部消费者和二进制中没有引用。没有重新审查所有原件的再分发许可。

方案中的 sources.json、data/snapshots、web/pages 等属于早期目标示例，实际目录以 docs/architecture.md、docs/modules.json 和当前源码为准。

本轮没有部署 Cloudflare，也没有更改域名或线上站点。构建与发布保持分离。
