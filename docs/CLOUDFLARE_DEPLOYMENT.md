# 当前公开仓库与 Pages 部署

2026-12-14 更新。公开源码仓库为 https://github.com/chosenecho/jingweizhi 。保留已有 main 分支历史，提交当前结构重构。源码通过明确清单纳入，原始证据、缓存、历史构建、机器工具和凭据不进入仓库。正式目录输入约 51 MiB，低于 GitHub 100 MiB 单文件硬限制，首次克隆会包含它。受限原件及完整重建所需的本地证据不随公开源码发布。

正式入口为 https://chosenecho.dpdns.org ，Pages 为 https://jingweizhi.pages.dev 。本次部署为 https://e90502f3.jingweizhi.pages.dev ，源产物为 dist/refactor-maintained，197 项指标、179920 条批量目录记录、134 条遥感场景和 4 个候选估计。

用户此次提供的 chosenehco.dpdns 与已管理域名拼写不同，且未包含 .org。本次沿用账号中实际存在、此前已配置的 chosenecho.dpdns.org，没有注册新域名。

## atlas 域名入口

2026-12-14 增加 https://atlas.chosenecho.dpdns.org ，作为同站点的独立入口。DNS-only CNAME 指向 cf.090227.xyz，TTL 300，Worker 路由指向 jingweizhi-pages-edge。证书已覆盖 *.chosenecho.dpdns.org。公共 Cloudflare DNS 返回 CNAME 和两个入口 IP，指定解析 IP 的 HTTPS 请求通过证书校验，首页哈希与当前产物一致。本机曾缓存新域名不存在的结果，普通请求暂有握手失败，公共解析已生效。原根域入口保持不变。

本机 cf CLI 的独立 OAuth 凭据具备 DNS 权限，可执行域名维护。Cloudflare 连接和 Wrangler 默认凭据的权限不足不能代表 cf CLI 的权限。部署时使用 deployment/edge/wrangler.jsonc，已同步保留根域与 atlas 两条路由。

## 网络配置

参考 https://2x.nz/blog/cf-fastip/ 的 Worker 路由方案，沿用 DNS-only CNAME 到 cf.090227.xyz，入口 Worker jingweizhi-pages-edge 固定回源 jingweizhi.pages.dev。没有修改其他域名、TLS 模式、邮件或代理服务。当前 OAuth 不具备 DNS 记录读取写入权限，本次未改 DNS，已通过正式 HTTPS 域名验证 Worker 回源响应。第三方优选域名会变化，需要持续关注可用性。

未进行中国大陆电信、联通和移动实测，因此不能宣称已测得国内加速幅度。未购买额外套餐或配置收费加速。回退方式为将根域名 CNAME 指向 jingweizhi.pages.dev 并开启代理，保留现有 Worker 路由。修改 DNS 需要具备相应权限。

## 构建和发布

```powershell
python -X utf8 manage.py test
python -X utf8 manage.py check dist/your-site --browser
python -X utf8 deployment/prepare-pages.py dist/your-site work/pages-next
wrangler pages deploy work/pages-next --project-name jingweizhi --branch main
```

Pages 单文件限制通过 8 MiB 哈希分块和 Pages Worker 按原 URL 流式重组解决。大文件请求消耗 Functions 额度，入口请求消耗 Worker 额度。保留原有 GET、HEAD 和单段 Range 下载。

本次两种域名的首页、指标数据哈希与本地一致，数据库及目录脚本的 8 MiB 跨块 Range 字节一致。记录在 work/pages-maintained-live.json，上传日志在 work/pages-maintained-deploy.log，线上浏览器记录在 work/pages-maintained-browser.log。

这是直接上传部署，尚未连接 GitHub 自动构建。推送源码不会自动修改线上站点。此前生产部署 794de1ce-a1fd-477e-81d4-1f216c130a37 保留用于回滚。

## 早期部署记录

# Cloudflare Pages 线上部署

2026年12月14日部署完成。

- 正式入口 https://chosenecho.dpdns.org
- Pages 源站 https://jingweizhi.pages.dev
- 本次版本 https://794de1ce.jingweizhi.pages.dev
- Pages 部署ID 794de1ce，对应194项指标和179,447条批量目录。
- 入口 Worker 为 `jingweizhi-pages-edge`，版本 `05a74436-e161-4e4d-97ed-f40f4fa715f6`。

## 访问与数据路径

按 https://2x.nz/blog/cf-fastip/ 的 Worker 路由方案配置。根域名使用DNS-only CNAME `cf.090227.xyz`，TTL 300秒。路由 `chosenecho.dpdns.org/*` 进入固定源站Worker，再访问Pages。未修改其他子域名、邮箱或既有代理服务。域名证书验证通过。

社区域名是第三方可变依赖。本次公共DNS返回104.21.71.249和172.67.172.155，两者均通过TLS及首页内容一致性检查。当前测试出口为NRT，未进行中国大陆三网测速，无法据此声称国内速度提升。没有部署定时优选或自动故障切换。若社区入口故障，可将根域名CNAME改为 `jingweizhi.pages.dev` 并开启Cloudflare代理，保留Worker路由，恢复官方入口。

## 超限文件

Pages单文件限制25 MiB。将6个超限原文件拆为8 MiB、SHA-256命名的静态分块，通过Pages高级模式Worker按原URL流式重组，支持GET、HEAD及单段Range。保留完整数据库、GIS、CSV及前端目录数据，未删减下载。大文件请求会消耗Pages Functions额度，域名请求会消耗入口Worker额度。未升级付费套餐，未启用R2或额外收费服务，仍需留意账号现有套餐和额度。

静态HTML和脚本要求重新验证缓存。内容哈希分块缓存一年。原路径内容哈希保持一致，上传产物另加 `_worker.js`、`_routes.json` 和 `_headers`。

## 复用部署

```powershell
python -X utf8 deployment/prepare-pages.py work/frontend-data-expanded work/pages-next
wrangler pages deploy work/pages-next --project-name jingweizhi --branch main
wrangler deploy --config deployment/edge/wrangler.jsonc
```

使用新的输出目录。先完成对应本地数据和浏览器验收，再上传。`cf` CLI在本机委托构建时出现Windows `spawn EFTYPE`，实际使用已登录的Wrangler完成部署。入口部署的生效配置为 `deployment/edge/wrangler.jsonc`，同目录的 `cloudflare.config.ts` 保留故障排查尝试配置。

## 线上验证

`work/cloudflare-live-check.log` 保存本次结果。首页、194项指标数据和51 MiB完整目录脚本下载哈希与本地一致。6个超限文件各验证首部、8 MiB跨块及末尾Range字节。线上国家档案、目录、国家筛选遥感页和排名通过Chromium检查，360及1280像素宽度无横向溢出，无页面脚本错误。原本预览与离线包保留。

旧生产版本 `b2e6e35f-5273-461d-9232-45dab32f9237` 可在Pages部署历史中回滚。入口Worker版本与DNS变更回执分别见 `work/edge-deploy.log` 和 `work/cf-root-created.json`。
