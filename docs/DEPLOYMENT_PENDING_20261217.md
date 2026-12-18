# 12 月 17 日版待部署记录

状态：**本地部署包已准备并校验，尚未上传。** 只有收到明确确认后才执行发布命令。

## 候选版本

- 站点：`dist/jingweizhi-20261217/site`
- 指标：206 项八领域指标
- 站点文件：4,491 个
- 站点清单 SHA256：`9cff853b10b70426c08b15100b02578a130bb85a59d139c211a3bfc7affc7017`
- 现有最末次有记录的线上版本：2026-12-14 的 197 项指标版本。12 月 17 日的本地版没有部署。

## 已完成的准备

1. 用 `deployment/prepare-pages.py` 生成待上传目录 `work/pages-jingweizhi-20261217`。该目录有 4,553 个文件、约 1,195.5 MiB，只用于上传，仍被 Git 忽略。
2. 6 个超过单文件限制的资源按 8 MiB 拆成哈希分块，由 Pages 的 `_worker.js` 在原 URL 重组。它们没有从站点删除，也没有删减下载内容。
3. 逐文件从待上传副本重建并核对：4,491/4,491 个原站点文件与 `site` 中的 SHA256 一致；6 个大文件重建后全部一致（`atlas.sqlite`、`directory-data.js`、`directory-records.csv`、`districts.geojson`、`international.csv`、`resilience.gpkg`）。
4. `_worker.js` 通过 Node 语法检查；本机 Wrangler 4.156.0 可运行，并确认支持 `pages deploy`。机器校验记录在 `docs/data-audit/audit-20261219/deployment-prepare.json`。

## 负责人调整的继续工作口径

许可审核记录、地图门禁结果和逐资产清单都保持原样，没有新增任何“已核准”结论。负责人已于 2026-12-19 表示，不再把许可作为继续其他工作的阻塞项。本记录只准备部署包，不把准备动作解释为新的公开发行审核结论。

是否执行上传仍由负责人明确确认；本次没有执行上传。

## 收到明确确认后要执行的动作

在项目根目录、已登录且凭据可用的终端中：

```powershell
# 1. 先记录当前线上部署，保留回滚点（只读）
wrangler pages deployment list --project-name jingweizhi

# 2. 上传已校验的待发布目录到现有 Pages 项目的 main 生产分支
wrangler pages deploy work/pages-jingweizhi-20261217 --project-name jingweizhi --branch main
```

只有入口 Worker `jingweizhi-pages-edge` 的代码或路由本身有变更，才另外执行 `wrangler deploy --config deployment/edge/wrangler.jsonc`；本次只更新站点内容，不应无故改入口 Worker。

上传完成后还需验证：

- `https://chosenecho.dpdns.org` 与 `https://atlas.chosenecho.dpdns.org` 打开的是新部署，首页链接到 `world.html`；
- 线上 `index.html`、`world.html`、`strength-data.js` 的 SHA256 与本地对应文件一致；
- `atlas.sqlite`、`directory-records.csv` 等大文件 URL 能完成下载，并抽验首块、跨 8 MiB 边界与最后一块的字节；
- 线上浏览器打开排名、国家档案、世界地图，确认无脚本错误；确认后保存线上版本与验证记录。

若结果异常，在 Pages 部署历史回退到第 1 步记录的上一版本。回退操作属于对外变更，须再次取得确认。

## 明确未做

未运行 `wrangler pages deploy`，未修改 Pages 项目、线上内容、域名、DNS 或入口 Worker，未声称线上已经是 206 项指标版。
