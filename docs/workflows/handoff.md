# AI 维护交接

先读根 AGENTS.md，然后按任务选 docs/architecture.md 与 docs/workflows/maintenance.md。无需读取历史聊天。

## 修改指标

正式事实写入 data/curated，保留来源、原件哈希与口径。config/indicator-candidates.json 和 strength-extensions 负责采用项，config/indicators.json 负责 ID 展示归属。新增 ID 需要两部分一致。config/domains.json 管理合法主题与默认指标。统一检查会拒绝遗漏、未知分类和重复配置。

数据修改后生成新输入锁，不能覆盖历史锁。用显式 --inputs 集成到新目录，再检查指标观测、排名和来源。不要因需要一个展示测试而在正式数据中编造观测。

## 修改页面

在 web/对应页面 或 web/shared 修改，公开文件名保持全局唯一。HTML 的脚本依赖和加载顺序记录在 docs/frontend-contracts.json，调整依赖时同步更新并运行测试。common/assets.py 构建时映射到公开根目录。离线页面使用传统脚本加载，目录通过 directory-loader 控制分片和失败重试。

## 定位实现

docs/modules.json 列出根兼容入口到源码模块。manage.py 管理构建和验收。根兼容脚本保留用于现有工具，新业务代码放在对应包。部分地理和日本专题内部仍沿用模块默认输出及缓存，完整任务通过隔离源码副本的 rebuild 执行，避免通过修改全局变量切换目录。

## 独立验证演练

```powershell
python -X utf8 manage.py test
python -X utf8 manage.py test --handoff-base dist/refactor-complete
```

演练复制源码清单到全新目录，增加一个临时指标及其分类，验证单一定义传播到生成指标和审计。它也更改一个临时页面并验证组装传播，运行输入锁、构建、检查与回滚后的字节比较。所有改动仅在临时副本，不修改正式数据或页面。

## 历史材料

已归档位置见 docs/history/artifact-index.json。只移动引用扫描未命中的普通目录，保留名称，文件不删除。扫描覆盖范围和局限记录在索引。外部使用者和二进制内容无法通过文本引用扫描证明无引用。有引用或未能完整读取的目录保留原位。

重新核查可运行 manage.py history --output 新报告.json。--apply 会移动未发现引用的目录，应先阅读报告。当前归档索引是实际移动记录，后续报告使用新文件名。

## 发布与验收边界

普通集成和演练不会部署。线上更新按 docs/CLOUDFLARE_DEPLOYMENT.md。快照集成、从原件重建和浏览器验收分别记录，不相互替代。当前状态与具体日志见 docs/REFACTOR_STATUS.md。
