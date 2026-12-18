# v13 地图对象身份复核

2026 年 12 月 15 日。以下数字来自单独的对象试构建，基础为 D:/map-platform-work/v12/final/site，试站为 D:/map-platform-work/v13/identity/site。正式站应另行复跑，新增图层会影响碰撞组数。审计只读，不访问网络，不自动合并候选，不更改许可或地理范围。

## 两项身份决定

v12 将 28 对科研组织归并，另两对的协会详情页与 ROR 域名不一致。本次核对同国、同类、同名记录和原有 ROR、协会快照，再检查协会页面直接列出的旧网址。两个网址均以单次 HTTPS 301 跳转到 ROR 的官网域名。另从旧域根路径跟随跳转、从新域根路径直接访问，两次读取的首页分别逐字节一致。摘要、跳转地址、HTTP 日期和复核日期保存在 data/curated/map-identities.json 的 redirects。证据只适用于已审查的这两个记录对，不建立通用域名别名。

| 主记录 | 协会所列旧链接 | 301 目标 | 保留的旧 ID |
| --- | --- | --- | --- |
| [GFZ](https://ror.org/04z8jg394) | [旧官网](https://www.gfz-potsdam.de/en/) | [GFZ](https://www.gfz.de/en/) | official-DE-HELMHOLTZ:cdf5ac85f10712480ff9 |
| [Helmholtz Munich](https://ror.org/00cfam450) | [旧官网](https://www.helmholtz-muenchen.de/) | [Helmholtz Munich](https://www.helmholtz-munich.de/) | official-DE-HELMHOLTZ:f3f63c75fb22097c34c8 |

主对象保留双方来源和原始记录，旧 ID 通过 aliases 回查。坐标仍沿用主记录原有精度，次记录一旦有独立坐标即拒绝合并。已登记的 30 对科研组织均完成复核。两对变更的 reviewed 取各自跳转核验日期，其他决定沿用原日期。身份表 SHA256 为 52f0842d86598f96f6a18695a3040af8b75063d8017a614723345ab253d60aac。

## 全量检查与未决范围

试站 2,217 个分片均通过摘要与条数检查。179,920 条目录来源键无重复，76 个对象来源 ID 下共有 257,278 个可查对象，255,880 个有位置，1,398 个无位置。另有 35 项无稳定 ID，只参与计数。原始条数 257,343 等于对象数、35 项补充和 30 个归并别名之和。逐片恢复稀疏属性，与 v12 比较，排除 identity_evidence 后所有保留对象字段相同，原有 28 个别名与全部 799 条关系不变。另从目录重算并逐条比对其中 798 条关系。

| 检查口径 | 仅同来源的组 | 涉及多来源的组 | 多来源且至少有一类重合的组 |
| --- | ---: | ---: | ---: |
| 同一所在实体、名称规范化后相同 | 2,490 | 2,312 | 1 |
| 有效锚点坐标数值完全相同 | 22,913 | 56 | 0 |

名称采用 Unicode NFKC、大小写折叠，保留字母和数字。坐标检查不填补缺失，不按近邻推断。两种检查可能命中同组，各列不能相加作为重复对象数。47 组为日本同区划的面和不同统计，其余 9 组含城市、组织及其他对象。19 组同名科研中心与科研组织保留原图层定义，跨类并无机构和场址一一对应证明。不能由同名推断运营主体相同。

426 个对象有目录关联或管理使用关系。没有一个已合并主对象可直接证明多个使用国。发现一组跨源、同类、同名且涉及不同使用国的候选，另有同名异类记录。该组含历史资料与目录关联，时段及权利性质没有共同证明，保留各对象、来源与原有关系，未认定联合运营。单测另以合成记录覆盖旧 ID 关系归主、多使用方并存、权属缺失与历史标识。异名、音译、坐标偏差、同源不同记录键、跨时期口径和无稳定 ID 的记录仍可能重复。未完成人工逐组核实，不能据此宣称全球独立设施总量或 M1 整体验收通过。

## 复验

从源码根目录运行。输出须为新目录。一般离线审计可同时省略 --evidence 和 --details，此时不核对站外归档。开启归档检查时读取本地两个按 ROR 编号命名的 HTTP 字段摘录 JSON、四份按域名命名的首页 HTML 和两份协会详情 HTML。首页仅供本地复核，不打入站点或源码包。

~~~powershell
$d = 'D:/map-platform-work/v13/identity'
$site = "$d/site"
$out = Join-Path $d ([guid]::NewGuid().ToString('N'))
python -X utf8 -m src.jingweizhi.geography.map_identity_audit --site $site --output $out --evidence $d --details D:/map-platform-work/v12/data
python -X utf8 -m unittest tests.unit.test_identity_v13 tests.unit.test_map_data_v12 tests.unit.test_map_platform tests.unit.test_map_relations tests.unit.test_map_integration -q
python -X utf8 -m src.jingweizhi.geography.map_review_evidence D:/map-platform-work/v12/final/site D:/map-platform-work/v12/data "$out/replayed.json"
Get-FileHash "$out/replayed.json",data/curated/map-identities.json
~~~

试站 verified/summary.json 给出按来源条数、碰撞组、关系与摘要，candidates.json 记录跨源候选，parties.json 按主对象列出各来源主张，aliases.json 列出旧 ID 去向。独立对照脚本与结果在试站上级目录 compare.py 和 compatibility.json。针对性测试 28 项通过。原件重放对照 ROR 与协会、主管部门资料，人工决定及跳转摘要由正式输入保留，跳转归档另交给审计工具校验。重放文件与正式身份表摘要一致。回退时切换至 v12 整站与其配套输入锁。
