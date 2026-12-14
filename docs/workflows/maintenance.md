# 维护流程

## 构建与检查

从项目根目录运行，也可使用 manage.py 的绝对路径。现有入口按脚本所在根目录解析项目文件。输出目录必须是新目录。

```powershell
python -X utf8 manage.py test
python -X utf8 manage.py inventory --output work/inventory-current.json
python -X utf8 manage.py integrate --base work/organized-release --output dist/refactor-preview
python -X utf8 manage.py check dist/refactor-preview
python -X utf8 manage.py serve dist/refactor-preview --port 8765
```

基础快照可换为带 SHA256SUMS.txt 的同版完整站点，必须完整提供该流程所需文件。示例中的旧发布目录只是当前工作区可用输入，程序没有硬编码此位置。正式源码包结合该快照可在新目录组装。源码包清单由 manage.sources 生成，包含正式数据和模块。

## 更新数据或指标

1. 在 research 中完成采集、事实提取及许可和覆盖核对，原件保留本地。
2. 将采用的数据写入 data/curated，保留来源和原件哈希。旧采集入口已改为写入此目录，运行后需审查差异。
3. 新指标在 config/indicator-candidates.json 或 strength-extensions 中登记，展示配置在 config/indicators.json 按 ID 定义，主题须已在 domains.json 中声明。
4. 运行相关数据测试，核对数量、缺失及来源变化后更新发布输入哈希。输入清单使用相对路径和 SHA256，不包含密钥。
5. integrate 构建新目录，再运行 check 与受影响浏览器测试。

修改配置后哈希不匹配会阻止集成。通过 `python -X utf8 manage.py lock-inputs --output config/releases/新版本.json` 显式生成新清单，旧清单保留。可以显式传入另一份经审查的 --inputs 清单，保持历史清单可追溯。日常构建不会隐式更新清单。

## 前端验收

```powershell
python -X utf8 test_frontend_fixes.py dist/refactor-preview
python -X utf8 test_strength_browser.py dist/refactor-preview
python -X utf8 test_country_frontend.py dist/refactor-preview
python -X utf8 test_directory_integration.py dist/refactor-preview
python -X utf8 test_remote_sensing_browser.py dist/refactor-preview
python -X utf8 tests/integration/directory_loading_browser.py dist/refactor-preview
```

也可以运行 `python -X utf8 manage.py test --site dist/refactor-preview --browser` 执行结构测试与全部上述浏览器流程。

按实际页面选择测试，涉及共享数据或加载方式时运行全部。离线 file:// 与 HTTP 都保留。验证来源弹窗、URL 恢复、缺失值、移动端和筛选后完整导出。目录、遥感和指标生成器各自产生自己的文件，由集成入口安排调用。

## 打包与部署

源码清单含 src、config、data/curated 与结构测试。集成测试会把清单复制到临时目录并检查输入、导入及构建。完整源码包仍通过 package.py 生成，离线组装需配套基础快照。公开数据的原始许可声明保持原样，evidence 原件不会因为本次整理自动纳入公开包。

部署独立执行，按 docs/CLOUDFLARE_DEPLOYMENT.md 验证线上哈希、浏览器及 Range。普通构建不会触发部署。

## 源码定位

旧脚本到实现的映射见 docs/modules.json。采集在 sources，地理在 geography，国家在 national，全球序列在 world，构建与核验在 pipeline。浏览器测试在 tests/browser，数据测试在 tests/integration。根脚本保留兼容执行，可继续使用上述命令。项目自有路径已锚定源码根目录，调用者传入的路径仍按调用工作目录解析。完整流程仍建议使用 manage.py。不要批量导入采集脚本验证语法，部分模块导入时有执行行为，使用 compile 检查。

前端新增与修改在 web/页面名 或 web/shared 下完成。发布文件名保持平铺且全局唯一，源码目录名不进入页面 URL。所有前端复制与国家页面读取共用 common/assets.py，新增资源无需修改手工清单。文件名大小写冲突会在构建时失败。

## 显式输出与路径验证

国家、评价、全球构建及审计可通过 --output 指定现有输出目录。全球构建仍需要完整证据，不因路径迁移而免除原始输入要求。国家与评价需已有 atlas.sqlite，日本国家档案还需 jp_cases.json 与 jp_sources.json。审计支持 --baseline 和 --lockfile，省略时使用源码根目录的正式文件。

```powershell
python -X utf8 country.py --output D:/temporary/site
python -X utf8 evaluate.py --output D:/temporary/site
python -X utf8 audit.py --output D:/temporary/site
python -X utf8 tests/integration/output_paths.py dist/refactor-paths
```

前三个命令修改指定目录内的数据库或生成产物，维护时应先复制到新目录。最后一个命令自行创建临时目录，在项目外工作目录重放国家、评价和审计，对照快照核对文件、数据库表、完整性和输出位置，不修改输入快照。

common/output.py 的 table 和 writejs 必须显式传输出目录。global_build 内旧同名函数保留兼容，并允许 root 参数。新增实现直接使用 common/output.py，避免导入其他业务模块的 OUT 作为隐式写入目标。
