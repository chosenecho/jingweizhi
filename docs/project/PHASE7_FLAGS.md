# 第七阶段首批 · 统计脚注与版本同步

2026-12-15 本地验收。[研究入口](../../work/phase7-flags/start.html)连接两组真实查询。[备份](../../work/phase7-flags/study.json)与[面板 CSV](../../work/phase7-flags/panel.csv)对应第一组。原第六阶段站点保留。

## 研究口径

当跨年组合包含 UIS.EXPGDP.TOT 时，允许按覆盖不足、序列中断和暂定数据复核全期固定组。只解析该来源对应的原始脚注类别。任一年命中即从筛选组中去掉该国，所有年份使用同一名单，多重命中保留全部原因。年度进出和原固定组不变。未勾选时旧版 CSV 格式不变。开启后另外导出条件、筛选组成员和排除说明。链接使用 uisDrop，备份含筛选时使用 v3，仍可读 v1 和 v2。

2021 至 2024 年名义 GDP、互联网使用率与研发占比联合研究中，UIS 2023 至 2024 年等权均值的变化在两来源共有的 20 国为 +0.0127015 个百分点，排除覆盖不足后的 14 国为 −0.00487。仅要求 UIS 研发数据的 58 国与筛选后 52 国均上升。两例用于观察样本影响，不能推断全球总体，也无法据此判断因果。

## 验证与恢复

基准为 work/phase6-panel/site。正式候选使用 manage.py assemble 的 --snapshot 指定基准，以 --output 输出至未存在的新目录。首轮测试发现初次 pageshow 二次读取规范化后的地址，丢失无效筛选警告。修复后在 verified-site 重新组装和验证。早期 site、compat、mini 仅保留诊断用途。

- [文件比对](../../work/phase7-flags/delta.json)显示 4,477 项中仅 compare.html、panel.js、panel.css、notebook.js、strength-compare.js 改变。65 份 web 源文件与成品逐字节相同。
- [Python 138 与 Node 58](../../work/phase7-flags/final-tests.log)、[站点检查及 2,490 项独立检查](../../work/phase7-flags/final-check.log)、[浏览器 38 项](../../work/phase7-flags/final-strength.log)通过。覆盖本地文件和 HTTP、异常查询、空样本、研究恢复、导出及窄视口。
- [原件复算对照](../../work/phase7-flags/verified.json)核对两组各八种条件的国家名单和逐年均值。跨浏览器上下文导入 v2 及 v3、重开后 CSV 一致。非法筛选备份被拒绝。

从项目根目录运行以下命令可复验。实验脚本仅在本机使用，运行会重写该批实验的兼容样本、下载和检查结果。

```powershell
$d = 'work/phase7-flags'
python -B -X utf8 manage.py test --node
python -B -X utf8 manage.py check "$d/verified-site"
python -B -X utf8 test_strength_browser.py "$d/verified-site"
python -B -X utf8 "$d/final-replay.py"
python -B -X utf8 "$d/final-compat.py"
python -B -X utf8 "$d/sync.py"
```

## 两版共用能力

旧公开站本地快照 dist/refactor-maintained 的四个数据文件配新比较页，共用 17 个页面及资源文件。缺少 UIS 时隐藏对应示例，不允许导出不完整的联合查询。直接使用旧规则时，776 行 WDI 面板只有索马里 2022 年互联网使用率 27.6% 一条观测的值、状态和原因存在差异。旧规则误判调查名中的 Budget，见[差异记录](../../work/phase7-flags/final-diff.json)。

在独立目录对旧数据调用现行 comparison_rows，互联网使用率和总和生育率的结果得到修正。[197 项对照](../../work/phase7-flags/sync.json)的最新值、排名、排除记录与新版对应字段一致，WDI 样例导出逐字节相同。后续公开候选必须同步生成规则并重建数据，不能只替换页面。该实验未验证其余页面、公共网络性能、手机真机、陌生用户或公开发行资格。未修改旧站、第三方原件、实体范围或线上部署。
