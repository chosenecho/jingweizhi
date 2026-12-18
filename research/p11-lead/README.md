# 经纬志 2025 年缺口研究版

[地图](../../work/phase11-world/index.html) · [国家与指标](../../work/phase11-world/coverage.html) · [逐国计数](../../work/phase11-world/countries-2025.csv) · [重点国家全部位置和其他国家可查资料](../../work/phase11-world/gaps-2025.csv)

基准锁定在第十阶段，194 国、380 项序列、2021 至 2025 年。核心集为地图八个领域原先展开可见的 73 项。重点国家是本样本 2024 年名义 GDP 前 20，沿用原范围，不独列中国大陆和港澳台。每个国家、指标的 2025 年缺口仅计一次。新增表不会改变原数列、名次与年度缺口。

原表列保留各机构公布的估计、暂定标记及单位换算。计算列按同版原件计算，包括 OECD 进出口和增加值比重、日本内阁府按自然年汇总的制造业比重及增速等。相关口径列涵盖不同分母、定义或币种，如 16 至 74 岁调查、能源供应、播种面积及其单产、日本本币现价。相关口径中的派生值仍属相关口径。一个缺口有多个来源时按原表、计算、相关口径的顺序只统计一次。原先美国制造业 BEA 旁证另计，不重复记功。人口密度预测独立展示，排除于地图排名、指标库存和缺口计数。没有补充的条目可能是资料未发布、范围不适用或本轮未取得。

2025 年独立来源仅收录 2025 年，其他年份没有沿用这一专题的原件。全球 2025 年可比观测从 21,366 增至 22,599。新增的 1,233 条既有重合也有不同口径，不能直接用作旧缺口的填补数。20 国 73 项共 1,460 个位置，原有 767，其他来源原表 74，独立计算 12，仅相关口径 64，原有旁证 1，仍无补充 542。核心指标包含地区资料及不同机构的同主题指标，不能据此推断一国的总体数据质量。

## 复验

在项目根目录使用已锁定的本地资料。以下命令只读核对各来源、正式索引、导出与跨页面交互，逐项检查退出码。浏览器测试需要 Playwright 对应运行时。FAO GIEWS 17 份国别简报的图表为人工转录，逐表目视复核；脚本只复验原件、表图、转录清单及换算。原始证据位于 work/p11-*。第三方原件和研究版留在本机，未经发布审核。

```powershell
python -B -X utf8 research/p11-lead/sources.py
python -B -X utf8 research/p11-agri/check.py
python -B -X utf8 research/p11-crops/check.py
python -B -X utf8 research/p11-digital/check.py
python -B -X utf8 research/p11-mfg/check.py
python -B -X utf8 research/p11-tech/check.py
python -B -X utf8 research/p11-lead/check.py verify
python -B -X utf8 research/p11-lead/check.py site
python -B -X utf8 research/p11-lead/check.py chromium
python -B -X utf8 research/p11-lead/check.py firefox
python -B -X utf8 research/industry/verify_studies.py work/phase11-world
```

重建时用 python -B -X utf8 research/p11-lead/sources.py --build 从 inputs.json 锁定原件生成负责人部分。其他五包核验后执行 python -B -X utf8 research/p11-lead/build.py。写入 work/phase11-world，旧站只读。正式发布还需要重新审查许可、登记配置、锁定输入并完成集成和发行验收。
