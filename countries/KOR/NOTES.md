# 经纬志韩国专题

以香港日期 2026-12-14 为查阅截点。所有名称均为本专题中文译名，韩文机构、表名或行名保留在来源和定位字段中。观察年度、表的更新日期和查阅日期分别记录。补充材料只讨论全国层面的民用统计、公共服务、灾后恢复和国防本预算。站点运行与离线核验均无需联网。

## 如何复核

在项目根目录执行以下命令。前两项只使用 Python 3.12 标准库。

~~~powershell
python countries/KOR/verify.py
python countries/KOR/generate.py
python countries/KOR/verify.py
~~~

第一行只读验证。第二行从固定输入重建 profile.json，第三行再核验。测试副本只需本目录的七个发布文件。用绝对路径从别处运行也可。校验器检查重建结果、时间窗口、单位、来源引用、逐年分项、差异容限和主要文中计算。它无法证明所有原文解释和人工摘录正确。

|文件|内容|
|---|---|
|profile.json|统一站点接口，含15个领域、57条来源记录、127条序列、604个标量观测和3个历史案例|
|tables.csv|UTF-8，以竖线分列，把国家指标体系的韩文完整行路径映射为中文指标、单位和定义。代码为四位指标号或六位表号，四位号默认加01|
|enara.json|从41张韩国国家指标表精简提取的事实及表名、更新日期、原始响应SHA-256，未保存原表版面|
|enara.py|识别合并行头、分列年份、以年份为行的电量表和商品排名表。进口商品按名称跟踪，排名变化不改变指标。日期取指标说明页的最近更新日|
|generate.py|拼合国内资料、国际运输论坛数据、统计公报与按年替换来源，含编辑说明和案例。OECD、贸易总额、稻米、本预算早期值与个别人工复核项作为精简输入写在脚本中|
|verify.py|无网络离线检查，可选读取私有缓存复查原件|
|NOTES.md|本说明|

发布文件实际共 **七个**，上表含说明、三个Python脚本、两个JSON和一个CSV。

## 观察窗口与验证层次

|公开资料可核对的期段|序列数|说明|
|---|---:|---|
|2021至2025|97|完整自然年或各年指定时点|
|2021至2026|5|稻米调查三项、国防本预算两项|
|2021至2024|16|ITF部分铁路与货运、面级地区供水、研发支出、自然灾害损失与恢复费用|
|2021至2023|3|ITF铁路、公路和巴士旅客周转量|
|2023至2025|4|关税厅十强进出口商品中的半导体、原油及天然气|
|2025至2026|2|联合国经常预算分摊额和分摊率|

102条序列涵盖2021至2025每年。2026年的7条记录来自已有明确观测窗口的收获调查和预算，未使用贸易年内累计或财政预测冒充决算。2025年官方发展援助按暂定值处理。2025年自然灾害全国年报未在所取的两张同口径表中出现，留空。工程和临时住房的后续检查写在案例中，不能补作年报观测。

- 国家指标表有41条响应哈希。再加韩国贸易协会、国防部历年表、2026年稻米PDF及ITF CSV共45条原件哈希。SHA-256针对下载响应正文，网页格式或临时标识变化也可能改变哈希。其余网页和白皮书的程序化完整下载未作发布凭据，哈希留空。
- 57条来源包括同一部门的不同表、定义页、同一调查的不同载体，不能解读为57次独立调查。可按条目里的原始链接查证。国家指标表对应的说明页由 enara.meta_url(code) 生成，包含负责机构、方法、更新日与附件。例如[道路现况说明](https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1206)与[各类道路日均交通量](https://www.index.go.kr/unity/potal/main/EachDtlPageDetail.do?idx_cd=1212)。
- 国际交叉核对使用[OECD / ITF Annual transport trends，韩国年度CSV](https://sdmx.oecd.org/public/rest/data/OECD.ITF,DSD_TRENDS@DF_TRENDS,/KOR.A.....?startPeriod=2021&endPeriod=2025&format=csvfilewithlabels)。按REF_AREA、FREQ、MEASURE、UNIT_MEASURE、TRANSPORT_MODE、VEHICLE_TYPE及INFRASTRUCTURE_TYPE区分序列。UNIT_MULT为0、3、6时分别以原单位、千、百万列示。下载只取韩国，排除缺测值。铁路货运周转量2021至2024与韩国铁道公社一致。公路总长、高速国道里程、有人身伤害的交通事故及死伤人数、港口集装箱吞吐量共6项在2021至2025逐年按韩方表精度核对。国际表可能同源，不能据此断定原始调查无误。
- [韩国贸易协会汇总](https://stat.kita.net/stat/kts/ktsMain.screen)取“수출입 총괄”中完整年份。2025年出口709,330百万美元，进口631,895百万美元。年报回修后与[关税厅2026年1月15日月报](https://www.customs.go.kr/kcs/na/ntt/selectNttInfo.do?bbsId=1362&mi=2891&nttSn=10153743&nttSnUrl=43fb60832c401f08c74cbb688a890352)的709,407与631,751不同。月报已说明年度统计确定前仍会调整，未把两个版本混接。
- [韩国国防部预算趋势](https://www.mnd.go.kr/mnd/193/subview.do)仅使用第一表“본예산 기준”的全国总额和一般会计占比。2025和2026年与国家指标表169901相符，2021至2024逐年指定国防部原表来源。该站点在部分网络环境下会拒绝浏览，离线检查可用随包录入值。
- [国家数据处稻米报告](https://mods.go.kr/board.es?act=view&bid=228&list_no=447924&mid=a10301080700)印刷页4、PDF第8页“가”取92.9%加工率的国家数据。单产仅水田稻，稻作总面积与总产量包含旱稻，避免强制乘法恒等。
- [OECD韩国发展合作概况](https://www.oecd.org/en/publications/development-co-operation-profiles_04b376d7-en/korea_d358baed-en.html)用于核对2025年总额、占国民总收入的比率和不变价格变化。原表以百万美元计，双边与多边之和可和合计相差1个单位。

## 保留的差异和复算示例

1. [民航货运表125601](https://www.index.go.kr/unity/potal/eNara/sub/showStblGams3.do?freq=Y&idx_cd=1256&period=N&stts_cd=125601)将2023年国内航空货运列为212吨，与表内同比下降7.4%冲突。直接核读[2023航空安全白皮书](https://www.airportal.go.kr/file/htmlOpen/upload/library/2023%20%ED%95%AD%EA%B3%B5%EC%95%88%EC%A0%84%EB%B0%B1%EC%84%9C.pdf#page=21)表1-9的212,436吨。相较2022年的229,355吨复算下降7.4%。只替换该年该项，refs记载白皮书及表号。总货运含行李和邮件。
2. 2021年高速国道日均三类车之和为50,914辆次，合计表为51,004，相差90。2022至2025均可相加吻合。2025年地方道表中为5,910，较2024年的5,872增加，文字说明却称下降。按原数值保留，未采用说明里的负增速。道路里程不可直接作为铺装率分母。
3. 2024年广域电铁客流的跨年差异未获解释，既不补平也不将其直接归因于服务变化。2024年移动通信固移合表275504为89,223千线，按运营商分表275502的总计为84,602千线。全期选同一固移合表，标出差异。
4. 每期国家债务合计与中央加地方差额不超过0.1万亿韩元。贸易港总计费吨和各分项、标准箱与分项各允许1个原表单位的舍入差。2025年集装箱增量可复算为转运增加526、进出口减少153、沿海增加2千标准箱。分项变动合计375，独立公布的总额变动376，差1千标准箱。
5. [4月底恢复通报](https://www.mois.go.kr/frt/bbs/type010/commonSelectBoardArticle.do?bbsId=BBSMSTR_000000000008&nttId=125701)的10,135项包括1,031项山火项目。比较[6月底竣工通报](https://www.mois.go.kr/frt/bbs/type010/commonSelectBoardArticle.do?bbsId=BBSMSTR_000000000008&nttId=128432)时，仅取相同规模的9,104项作分母。工程完成数由6,220升至8,534。住房案例使用[三地周年通报](https://www.korea.kr/news/policyNewsView.do?newsId=148960951)，另列[庆北五地安置情况](https://www.mois.go.kr/frt/bbs/type010/commonSelectBoardArticle.do?bbsId=BBSMSTR_000000000008&nttId=129646)，未混用地区范围。

## 刷新和使用条件

可选执行 python countries/KOR/enara.py --fetch。程序只读取公开统计页，将尚未缓存的响应和候选简表写入 cache/candidate。需 requests、beautifulsoup4 和网络。已有候选目录会保留，另一次刷新宜使用干净的本国目录副本。脚本逐表报告哈希、日期、事实字段的差异，遇到行列变更时停止核对，绝不覆盖随包数据。更新窗口、处理异常年份或更换部门口径需同步检查 tables.csv、解读与测试。其他来源按表号和定位手工更新。

研究环境还可运行 python countries/KOR/verify.py --cache。它使用 BeautifulSoup 和 PyMuPDF 回读本地研究原件，核对41张指标表、ITF序列、贸易汇总、本预算与稻米表。原始缓存包括各表代码.html、四位代码m.html、DSD_TRENDS@DF_TRENDS.csv、mnd.html、kita.html 和 rice26.pdf。原件不随公开包分发，发布后的日常验证只需默认命令。

[韩国国家指标体系版权政策](https://www.index.go.kr/unity/potal/Policy.do?lrgeClasCd=010&policyCd=policy_04)区分公共开放许可类型。韩国国家数据处 지표누리，2026年更新，www.index.go.kr，各表责任单位、原题和链接见 profile.json。这里只保留选定事实与自行撰写的分析，未将原网页、整张第三方表格、配图或政府发布物重新授权。国家数据处2026年稻米发布页标注KOGL第1类，署名见上。行业协会资料和其他机构的许可须按各自发布页复核。

OECD (2026), Annual transport trends, International Transport Forum, OECD Data Explorer, [Korea annual series](https://sdmx.oecd.org/public/rest/data/OECD.ITF,DSD_TRENDS@DF_TRENDS,/KOR.A.....?startPeriod=2021&endPeriod=2025&format=csvfilewithlabels), accessed 2026-12-14. 采用部分年度值并翻译、折算单位和计算变化。[OECD条款](https://www.oecd.org/en/about/terms-conditions.html)所要求的来源说明与后续署名义务应随再分发和再许可保留，第三方限制另计。项目代码许可仅适用于自有代码。
