# 当前架构

## 数据流

```text
research 与 evidence → 审核与提取 → data/curated + config
已验证基础快照 + 正式输入 → manage.py integrate → 新站点
新站点 → check 与浏览器测试 → 明确执行部署
```

原始重建入口 rebuild 与快照组装 assemble 继续保留。integrate 是当前扩展数据的正式入口，基础快照必须显式指定且通过文件哈希核对。它不会读取 work 或 candidate 目录中的脚本，不会自动发布。

## 模块职责

| 路径 | 职责 |
| --- | --- |
| src/jingweizhi/pipeline | 输入哈希验证、集成编排、库存报告 |
| src/jingweizhi/indicators | 八领域指标、分类校验、覆盖与排名 |
| src/jingweizhi/directory | 目录记录、国家摘要、CSV |
| src/jingweizhi/remote_sensing | 场景、估计和遥感摘要生成 |
| src/jingweizhi/sources | 已采用官方来源的结构化输入读取 |
| src/jingweizhi/common | 项目根路径 |
| src/jingweizhi/geography | 地理边界、地区统计、地形与空间分析 |
| src/jingweizhi/national | 国家档案及 japan 专题 |
| src/jingweizhi/world | 全球序列、交通、月度与评价 |
| tests/browser 与 tests/integration | 浏览器流程及数据集成测试实现 |
| src/jingweizhi/pipeline/library.py | 资料库与文件清单，make 接受输出目录参数 |
| web | 按页面和共享逻辑分目录的静态前端源文件，common/assets.py 映射为原发布文件名 |
| countries | 国家专题及其独立验证 |
| config | 八领域、指标 ID 展示归属、候选指标、发布输入哈希 |
| data/curated | 已采用的结构化数据及来源信息 |
| archive/legacy-root-inputs | 迁移前根目录输入，仅保留历史基准 |

根目录 64 个旧脚本为兼容入口，实际实现位置见 docs/modules.json。导入别名保留模块对象与全局状态，命令调用使用 alter_sys 保留 unittest 的 __main__ 查找。内部模块使用包导入。manage.py 与 publish_pages.py 保留为操作入口，round6_import.py 兼容官方输入读取。

前端每个公开文件名必须唯一，映射拒绝大小写冲突。HTML、CSS 与脚本仍引用原相对资源名，构建只把文件复制到发布根目录。新增页面在 web/对应功能 下添加，公共文件归 web/shared。

## 分类与来源

八领域是浏览分类，十五领域是原有研究专题分类。两者的序号不互换。config/indicators.json 用稳定指标 ID 指定领域、主题及核心展示。生成器要求每个实际指标都有配置，并核对领域归属。前端读取生成结果，不根据名称推断分类。

正式数据保留来源 URL、原件 SHA256、版本、许可及范围限制。当前输入锁由 `src/jingweizhi/pipeline/integrate.py` 的 `CURRENT_INPUTS` 指定。历史清单留作对应批次的证据。原件复核和采集属于独立步骤，日常构建不要求重放网页采集。

### 比较目录和浏览器索引

`strength-data.js` 是完整的八领域下载与核验对象。`indicators/client.py` 从同一结果生成 `strength-index.js`，保留每个条目的最新有效年份、年度排名顺序、名次、排除原因、缺测说明和扩展观测。扩展脚注按原文去重。整套数据与索引必须同时更新。

页面先载入 `nations.js`，再载入索引、`strength-reader.js`、`catalog.js` 和 `strength-ui.js`。读取器按访问需要展开各指标的最新值和年度榜单，数值和脚注直接引用基础或扩展序列。排序、并列和年份选择由 Python 生成器完成。资料页仍提供完整下载。`tests/integration/urban_browser.py` 在实际浏览器中强制读取所有字段，与完整目录逐项比对。

`urban.html` 使用城市人口、城市人口占比、总人口的相邻两年值和末年官方增长率，单独判断可比资格。城乡用电的核查提示不改变原值和样本。联合比较使用同年条件，固定样本还要求窗口内逐年有效。三种名单的条件各自显示。个人研究的第 4 版备份可保留专题分组及阈值。只有保存这类研究时才需要新版格式。

## 尚存依赖

基础数据库和地理产物仍通过显式基础快照传入。完整原始重建继续依赖 locks.py 与本地 evidence，尚未完成全量重建演练。目录按国家分片，国家筛选只加载关联国家分片，全部资料加载全部分片。旧 directory-data.js 保留作完整下载与核验基准，页面不再请求它。项目自有输入、缓存、默认 atlas 及 .deps 路径基于 common/paths.py 的源码根目录解析。调用者传入的相对路径仍相对于调用工作目录。国家、评价、全球构建与审计支持显式输出参数，旧调用省略参数时保留模块默认 OUT。common/output.py 提供显式目录的表格与脚本写入。部分地理和日本专题仍使用模块级状态及导入时执行行为，不能批量导入以执行全量测试。历史交付目录尚未移动。
