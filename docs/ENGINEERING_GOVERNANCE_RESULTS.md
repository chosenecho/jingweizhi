# 工程治理实施记录

更新日期：2026-12-14

本记录对应 `docs/ENGINEERING_GOVERNANCE_PLAN.md`。本轮在现有工作区执行一次性治理，保留治理开始前已有的未提交材料。没有运行线上部署。

## 基线与运行环境

- Git 基线：`6113849ac0c88453fbaeae72f663092032cecde2`，分支 `main`。
- Python：CPython 3.12，解释器 `C:\Users\ChosenEcho\AppData\Local\Programs\Python\Python312\python.exe`。当前 `python` 命令指向不可启动的 Windows Store stub，因此本轮明确使用上述解释器。
- 基线库存：`work/governance-inventory-2026-12-14-r1.json`，由 `manage.py inventory` 生成。该文件处于忽略的本地 work 目录，不作为正式交付输入。
- 正式输入清单：`config/releases/organized-inputs.json` 中 13 个文件均存在且 SHA-256 一致。隔离集成输出为 `dist/governance-validation-2026-12-14`，未覆盖任何历史站点。
- 源码和正式数据：`src/jingweizhi`、`web`、`config` 和 `data/curated` 在本轮基线调查中未作批量替换。此前已有的 README、部署及研究材料变更保持原样。

## 正确性检查与代码调整

### 指标不变量性质测试

新增 `tests/unit/test_indicator_properties.py`，使用固定随机种子生成合成数据，覆盖以下性质：

- “最新可得”选择合格的最大年份，明确年份查询只选择该年。
- 排除预测、预算与计划值标记，保留零值并排除缺失、布尔和非有限值。
- 竞争排名等于严格大于当前值的记录数加一，且按值和唯一 ID 的排序不依赖输入排列。
- 在 `python -O` 下校验依然执行，非法数据不能依赖会被优化掉的断言来拒绝。

原 `src/jingweizhi/indicators/build.py` 使用 `assert` 检查扩展来源许可、URL、哈希、ID、实体、年份、重复观测和数值。Python 优化模式会移除这些断言。本轮将输入校验改为显式 `ValueError`，并将发布结果及域完整性检查同步改为不会被优化掉的检查。

有针对性的 10 项性质与指标回归测试通过。首次测试中发现新增的优化模式子进程测试代码拼接有语法错误，已修正后通过。

### 性能调整

`web/directory/directory.js` 原来在每次搜索键入时重新进入异步加载流程并重新组装全部已加载记录。现已将国家和来源变化保留为目录加载触发器，类别和关系筛选及文本搜索直接复用已加载记录；搜索输入使用 120ms 防抖，分页操作也直接复用当前数据集。目录行数、过滤谓词、筛选 URL 状态和完整结果导出逻辑保持原实现。

本轮没有测得前后端到端性能数值，故此更改属于经代码路径检查的工作量削减，尚不能宣称实际响应速度提升或达到任何倍率。应在相同 fixture 下记录筛选响应、网络请求数和 CSV 集合并完成浏览器回归后再报告性能结论。

### 边缘路由核对

只读检查 `deployment/edge/index.js`、`deployment/edge/wrangler.jsonc` 与 Worker 配置。Worker 将原请求的路径和查询参数转发到固定 Pages 源站，并支持 GET 与 HEAD。`/assets/*` 使用同一代理路径，源码中没有把资产路由改写到错误目录的规则。未发现这轮需要修复的资产路径缺失，因此保留现有 edge 行为及既有部署配置改动。

## 历史缺陷和隐含不变量审计

只读审计的主要证据：

- `work/audit-interaction-report.md`、`work/audit-interaction-results.txt` 及相关 CSV 记录排名页历史返回状态不一致、比较页国家变更覆盖年份、未知实体回退到日本、跨页上下文丢失、无共同年份误报、缺年曲线和精度显示等问题。
- `docs/FRONTEND_FIX_PLAN.md` 和 `docs/FRONTEND_FIX_DELIVERY.md` 记录相应修复。交付记录称固定专项测试从修复前 38 次中 34 次失败，修复后 38 次通过。`tests/browser/frontend_fixes.py` 目前包含 19 个场景，在 file 和 HTTP 两种模式运行。
- `tests/integration/strength.py` 已覆盖零/缺失/非有限值、最新年份、标记、负值和竞争排名。本轮为这些规则增加固定种子合成性质。
- `tests/integration/directory_loading_browser.py` 覆盖 HTTP 与 file 离线、目录分片、筛选、计数及 CSV。尚未对目录筛选和导出实施随机浏览器性质测试。
- `tests/unit/test_structure.py`、`test_outputs.py`、`test_module_layout.py` 和 `test_completion.py` 分别覆盖输入哈希、路径、配置、输出隔离、源码入口、资源契约和导入副作用。

Git 中可见提交历史有限，提交说明无法恢复每次已修复问题。本轮不能证明找到了所有历史 Bug。生成指标扩展的逐条校验现已不依赖 `assert`，但其他模块仍需继续审计优化模式、导入副作用和状态隔离。

## 验证结果

| 检查 | 结果 | 说明 |
|---|---|---|
| `python -X utf8 manage.py --help` | 通过 | 使用用户 Python 3.12 的明确路径运行 |
| `python -X utf8 manage.py inventory --output work/governance-inventory-2026-12-14-r1.json` | 通过 | 输出至新的本地 work 文件 |
| 正式输入清单 SHA-256 | 通过 | 13 个文件均存在且内容哈希匹配 |
| 新性质测试与指标固定回归 | 10 项通过 | 未运行依赖发布快照的完整发布比较 |
| `python -X utf8 manage.py test` | 32 项通过 | 含本轮新增 4 项固定种子性质测试；在明确授权的沙箱外复测 |
| `python -X utf8 manage.py test --site dist/governance-validation-2026-12-14 --browser` | 32 项结构测试通过，6 组浏览器回归通过 | 前端修复 38/38；指标浏览器 24 项；国家专题、目录、遥感及目录分片 HTTP/file 流程通过，分片测试验证 country/full CSV parity 与失败重试 |
| `python -X utf8 manage.py check dist/governance-validation-2026-12-14 --browser` | 通过 | 校验 538 个发布文件、48 个国家档案、249 个实体、23 个 GIS 图层、评价独立核验，以及指标、目录、日本专题和地区页面浏览器检查 |
| Edge Worker `/assets/*` 路由 | 通过 | Node 执行测试确认资产路径和 query 原样代理到固定 Pages 源站，POST 返回 405 |
| `node --check web/directory/directory.js` 与 `node --check deployment/edge/index.js` | 通过 | JavaScript 语法检查 |
| `tests.integration.strength.SelectionTests.test_published` | 未通过 | 本地 `atlas` 与当前配置代次不匹配，差异约 71MB；不将历史发布目录作为当前正式基线，也没有覆盖或修复它 |
| 端到端性能基准 | 本轮未完成 | 没有冷/热重复样本、浏览器性能记录或前后结果比较 |
| 完整原始证据重建 | 本轮未运行 | 依赖本地证据和长时间处理，已有状态报告中的旧证据未冒充为本轮验证 |

单独直接调用 `tests/integration/strength.py` 时，沙箱禁止访问 `dist` 产物目录，故没有作为有效验收结果。首次不受限结构测试时，旧 `atlas` 与当前配置代次不匹配，无法用旧产物作为当前正确性基准。随后在本轮新建隔离站点上运行 `manage.py check --browser`，其重建后的指标验证及浏览器验收全部通过。

## 未完成与风险

- 目录搜索变更已通过当前目录、前端修复和分片浏览器回归，覆盖 HTTP 与 file 离线、URL 恢复、筛选、计数、CSV parity 及分片失败重试。尚未对大量连续键入的 p50/p95 延迟进行专项测量。
- 尚未形成全量/增量构建、验证、首屏和地图操作的可比性能基线，因此无法量化速度收益。
- 生产代码净减少统计和 50% 挑战目标尚未完成。当前改动增加了测试，同时使数据校验更明确。
- 尚未使用 Hypothesis、约束求解器、模型检查器或证明助手。本轮性质测试用固定种子的标准库生成样本，属于有限测试证据。
- 全量浏览器、真实原始资料重建、所有来源许可复核、模块状态清理和全部历史 Bug 搜索仍属未验证或超出本轮证据范围。
- 没有修改、发布或部署 Cloudflare Worker，也没有改动域名和线上站点。
