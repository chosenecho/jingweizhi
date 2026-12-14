# 离线组装、静态部署与维护

## 阅读与本地预览

`offline.zip` 解压后可直接打开 `START.html`。若设备限制本地脚本，或需要预览网站路径，在源码目录运行下面的命令。路径可使用绝对路径。服务器只监听本机，按 Ctrl+C 结束。

```powershell
python -X utf8 manage.py serve ../atlas --port 8765
```

访问 [本机预览](http://127.0.0.1:8765/)。将 `../atlas` 换成实际解压目录。无需开发环境时也可在 `site.zip` 解压目录用 `python -m http.server 8765 --bind 127.0.0.1`。

## 不联网组装

解压 `source.zip`，在含 `manage.py` 的目录执行。使用标准 CPython 3.12，保持断言启用。输出须为新目录，避免覆盖原始快照。

```powershell
python -X utf8 manage.py assemble --output site
python -X utf8 manage.py check site
python -X utf8 manage.py serve site
```

程序核对 `snapshot/SHA256SUMS.txt` 的数据文件，再将 `web/` 代码与快照拼装成静态目录。修改前端后重新组装到另一个目录。若改过专题、地理数据或底层指标，则应走完整重建流程。`code.zip` 不含 `snapshot/`，可以在第一条命令加 `--snapshot ../atlas` 指向同批离线图集。

## 静态站点部署

`site.zip` 解压后，把含 `index.html` 的目录作为 Web 根或子目录。本站按相对路径加载资源，支持子目录。仅使用这一个目录的内容，避免把原始缓存、工作目录或构建环境放入公开目录。交付包本身不会发起部署。

- 静态文件服务器须允许单个数百 MiB 的文件及足够的总空间。先核对实际大小和服务商限制。数据库与 GIS 大文件仅在用户主动下载时读取，常规浏览不需要服务端数据库。
- HTML、JS 和 CSS 按相应类型和 UTF-8 发送。建议 JSON 用 `application/json`、GeoJSON 用 `application/geo+json`、CSV 用 `text/csv; charset=utf-8`、TIFF 用 `image/tiff`。SQLite 和 GeoPackage 可作为二进制附件下载。保留 `.js`、`.csv`、`.geojson` 等原始扩展名。
- 保持目录索引关闭，禁用脚本执行型后端，保留普通静态文件与 HTTP 范围请求。链接失效时应返回正确的 404，禁止把缺失的脚本自动改写为首页。
- 公开服务使用 HTTPS。先用带版本号的新目录做验收，验证地图、三维页、资料库下载和哈希，再切换站点入口。旧版单独保留以供回退。文件名跨版本复用，HTML 和数据脚本应支持重新验证缓存，避免不同版次混用。
- 自有程序按 MIT 发布。保留 `LICENSE`、站内“署名许可”、来源清单、第三方许可文本和使用说明。涉及第三方数据的再发布范围按各机构的许可及站点所在地规则处理。没有为本次交付创建线上项目、账户、域名或收费服务。

## 完整重建与浏览器验收

依赖与浏览器安装可能需要网络。已装好环境和原件时，重建和验证可离线执行。建议使用短路径、充足临时空间和 64 位 CPython。Windows PowerShell 示例使用虚拟环境的完整程序路径，避免依赖激活脚本。

```powershell
python -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python -m playwright install chromium
& $python -B -X utf8 manage.py countries
& $python -B -X utf8 manage.py rebuild --raw-dir ../evidence --output rebuilt
& $python -B -X utf8 manage.py check rebuilt --browser
& $python -B -X utf8 package.py --site rebuilt --output release
```

在 macOS 或 Linux 上可使用 `.venv/bin/python`。构建程序默认按 `manage.py` 所在目录解释相对路径。完整重建将锁定原件复制并复核到新的临时目录，依次建立基线、专题和空间表，运行校验，通过后才写出新目录。多国专题从自带的版本化资料重放，各专题的原始采集方式见单独说明。`package.py` 按白名单组装，检查压缩包 CRC、库表、SHA-256 和前端版本。`--staging` 仅供已有其他临时文件的开发目录使用，额外文件不会进包。

`verify.py` 校验清单、内部链接、外键、SQLite 完整性、GeoPackage 索引、CSV / JS 与底表一致性、覆盖及逐月版本。`verify_japan.py` 在完整重建时另对照原始统计表。浏览器验收涵盖真实静态目录的本地与 HTTP 访问、断网、WebGL 降级、地图交互、专题切换、筛选、移动视口、导出和评分复算。移动视口测试不代替真实手机或各种浏览器的兼容测试。

## 原件与更新

`sources.lock.json` 固定来源、文件名、SHA-256 和版本回执。原件缓存不在压缩包中。可在项目工作区使用同版 `evidence/`。具备来源使用条件并且需要重新获取原件时，显式启用 HTTPS 下载。原站可能换版、限流或无法连通，不能承诺多年后同一 URL 仍返回本次的字节内容。

```powershell
& $python -X utf8 locks.py check --destination ../evidence
& $python -X utf8 locks.py restore --destination ../evidence --allow-download
& $python -X utf8 locks.py probe --group japan-monthly --destination candidate-monthly --allow-download
```

- `check` 只核验指定目录已有文件，缺回执时会按锁定值写入对应回执。`restore` 可以指定匹配的 `--source` 本地原件目录。原件的体积或校验码发生变化时不会接受新内容覆盖旧档。
- `probe` 需要单独的新目录，生成 `comparison.json`。可按 `base`、`japan`、`japan-monthly`、`district`、`international`、`definition`、`crosscheck` 分组。它只重新查询已登记的网址，发现新一期报告仍需检查发布目录。网页变化也可能只是排版或时间戳变化。
- 新发布期先重新核对统计定义、许可、日期、估计状态、原始单元格和例外，再在独立候选工作区更新提取器、来源清单与测试。日本月表输入由 `monthly.py --inputs` 核验原件后生成，地区原件在 `district-files.txt` 中显式列出。维护者可在候选构建目录用 `locks.py record` 重新锁定一批已核实输入。该命令依赖已生成的日本来源字典和完整候选缓存。
- 在 `manage.py rebuild` 时可附加 `--previous ../old/atlas.sqlite`，按同一比较逻辑生成变动记录。切换版本前核对 `changes.csv`、`snapshot.json`、`schema.csv` 和 GIS 文件哈希，保留旧目录作为回退版本。本版提供手动触发的工具，没有创建定时任务。

## 核验交付包

在交付根目录使用 PowerShell 核对同级文件。站内的 `SHA256SUMS.txt` 可在对应的 `atlas/` 或 `site/` 目录用相同方法检查。哈希用于核对内容一致性，清单本身需要来自可信渠道。

```powershell
Get-Content -LiteralPath .\SHA256SUMS.txt -Encoding utf8 | ForEach-Object {
    $expected, $name = $_ -split '  ', 2
    $actual = (Get-FileHash -LiteralPath $name -Algorithm SHA256).Hash
    if ($actual -ne $expected) { throw "Hash mismatch $name" }
}
```

## 八领域新版检查

新版使用 strength.py 在构建阶段生成 strength-data.js 和 strength-audit.csv。完整 rebuild 已包含该步骤。仅修改网页时可从匹配的新版快照 assemble，修改指标规则时应先重新生成这两项产物，再更新清单。check 会拒绝过期产物。

```powershell
python -X utf8 strength.py candidate-strength-v1
python -X utf8 manage.py check candidate-strength-v1 --browser
```

默认根目录 atlas 在本次开发开始时为不完整旧构建，不能直接用来证明完整重建成功。本轮候选输入来自 checks/integrate-final/atlas，见 IMPLEMENTATION_STATUS.md。使用正式交付的 source.zip 可从其配套 snapshot 离线组装。
