# 国家档案前端首版

## 当前范围

本轮交付用于验证设计方向的真实数据国家档案。已更新 web/profile.html、web/profile-ui.js、web/strength-ui.js、web/strength.css。未改写数据生产系统，未发布线上站点，未覆盖现有离线包。

国家档案新增人口、名义 GDP、人均 GDP 和研发投入四项概览。八领域保留详细指标，配合年度趋势、领域跳转、排名和来源弹窗。设施与联系、交通底图和旧专题保留可访问入口。缺失值、非排名地区及有限目录覆盖明确提示。

本轮先沿用本地静态脚本和既有数据接口，以验证国家档案的布局及交互。全站路由、组件和数据访问架构仍待迁移，首页、排名、设施目录和比较页尚未完成视觉重构。

## 本地预览

work/frontend-redesign-v1/profile.html?id=JPN

可双击 profile.html，默认日本。页面读取同目录脚本，不需要联网。切换国家使用页首搜索。正式交付之前仍需统一全站设计并重新生成离线包。

## 验证记录

- manage.py assemble 使用 candidate-strength-release-v2/atlas 发布快照成功，校验 283 个文件。
- test_strength.py work/frontend-redesign-v1 的七项数据测试通过。
- test_strength_browser.py work/frontend-redesign-v1 的二十项离线及 HTTP 检查通过，无页面脚本异常。
- test_country_frontend.py work/frontend-redesign-v1 通过。覆盖五种国家与地区档案、四项概览、八领域、390 像素移动端宽度、来源弹窗、领域跳转、目录搜索、旧专题及跨国统计入口。
- manage.py check work/frontend-redesign-v1 通过，包括生成数据一致性、整包校验及 2490 项独立核对。
- 已检查 1440 像素桌面和 390 像素移动端截图。

原 atlas 目录缺少 SHA256SUMS.txt，且其 strength-data.js 与当前生成器输出不一致。因此没有将它当作本轮验收基准，也未覆盖该目录。

## 后续工作

完成国家档案设计验证后，将视觉系统和导航推广到世界地图、排名、设施与联系、比较及资料库，并迁移公共布局和交互状态。设施目录目前仍为少量公开选例，贸易伙伴数据尚不完整。真实手机、跨浏览器及完整全站可访问性检查尚未进行。
