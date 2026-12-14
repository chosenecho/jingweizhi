# 孟加拉国 · 2026-12-14

按财年结束年记 7 月至次年 6 月。资料按采集版本冻结，孟加拉银行持续更新同一链接。et 为 2026 年 11 月《经济趋势》，nag 为统计局国民账户，2026 财年 GDP 使用初值。2026 年 10 月汇款与就业另列。道路及家庭调查按原年标注。

## 复核

- 在项目根目录执行 python countries/BGD/verify.py，仅依赖标准库。build.py 可用本目录 values.json 和 sources.json 重建 profile.json。核验检查字节一致、出处、期间、五年覆盖及运输、银行卡、国际收支、用电和国民账户等分项恒等式。
- 如另有相同原件，依 sources.json 的 id 及扩展名命名为 nag.xlsx、et.xlsx、train.pdf、pock.pdf、fy25.pdf、fy24.pdf、early.pdf。安装了 PyMuPDF、openpyxl 的环境可执行 python countries/BGD/extract.py 原件目录 再核七份原件的 SHA-256 和 168 组摘值。重复版本财政部年报第 6 页单独交叉核对。人工阅读部分含 UNICEF 第 71 期报告第 3 页、铁路局表 18 早期客流、统计袖珍本表 12.4 及财政报告的住房差异。
- 央行表定位按原工作簿行列。数值缓存最多保留四位小数，展示最多两位。crore 为一千万。财政支出以 2024/25 财年报告附录同名项目 Actual 列相加，各分类不可重复合并。住房功能分类与后版摘要不一致，卫生摘要与分项合计相差 1 千万塔卡。铁路货运只取吨数。
- 数据出处为 Bangladesh Bureau of Statistics, Statistical Pocketbook Bangladesh 2025 与表中所列 RHD、Biman、BRTA、BTRC、BPDB、Petrobangla、Forest Department、Bangladesh Railway 等机构。依统计袖珍本版权页标注来源使用数据，不分发原书或其部分的复制件。余项只摘录公开统计事实并独立分析，第三方报告及工作簿不随包提供，项目开源许可不授予第三方原件的复制权。
