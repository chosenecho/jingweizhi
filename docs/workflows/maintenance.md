# 维护流程

## 构建与检查

先运行 python manage.py --help。使用上游发布者提供的包路径与已知清单 SHA256，不能把未知包自报的摘要当作信任依据。输出路径必须不存在。

~~~powershell
python -B -X utf8 manage.py build --package $package --sha256 $digest --output dist/preview-new
python -B -X utf8 manage.py check dist/preview-new
python -B -X utf8 manage.py test --node
python -B -X utf8 manage.py serve dist/preview-new --port 8765
~~~

from-library 是 build 的别名。build 不再接受旧站快照。数据修订、指标、分类、来源、专题和地图数据由世界资料库重新生成后交付。代码版本由 GitHub 管理；本机不维护版本库、回滚命令或备份恢复设施。撤回资料不得重新公开。

## 前端验收

维护 web 页面与 shared 目录。页面文件名变更时同步更新交付契约。浏览器测试需 Playwright、可用 Chromium 和可写临时目录。Node 测试独立于浏览器。

~~~powershell
python -B -X utf8 manage.py test --site dist/preview-new --browser --executable $chromium
~~~

核对离线打开、HTTP 浏览、国家切换、地图、比较和来源。浏览器历史失败项需与迁移前基准区分。构建、测试与部署分开执行。部署前阅读 docs/CLOUDFLARE_DEPLOYMENT.md，只发布站点输出，不上传本地资料包。
