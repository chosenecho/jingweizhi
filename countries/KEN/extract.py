"""Recreate the compact factual input from verified figures and KNBS statistical tables."""
from pathlib import Path
from zipfile import ZipFile
import csv, hashlib, io, json, os

ROOT=Path(__file__).resolve().parent
CACHE=Path(os.environ.get('COUNTRY_CACHE_DIR',ROOT/'cache'))
sources=[]
series=[]
def src(k,org,title,url,released,file=None,terms='仅摘录公开事实，原文、表格与图像不随代码转授权。'):
    digest=hashlib.sha256((CACHE/file).read_bytes()).hexdigest() if file else None
    sources.append(dict(id=k,org=org,title=title,url=url,released=released,terms=terms,sha256=digest))

def add(d,k,n,u,loc,v,note,p='自然年',kind='公开统计',start=2021,refs=None):
    if isinstance(v,list):
        v=dict(enumerate(v,start))
    values={str(y):a for y,a in v.items() if a is not None}
    record=dict(domain=d,name=n,unit=u,source=k,period=p,kind=kind,locator=loc,values=values,note=note)
    if refs:
        record['refs']={str(y):(dict(source=r,locator=loc) if isinstance(r,str) else r) for y,r in refs.items() if str(y) in values}
    series.append(record)

import re,sys
sys.path.insert(0,str(ROOT.parent.parent/'.deps'))
import openpyxl,fitz
workbooks={
    2:'https://www.knbs.or.ke/wp-content/uploads/2026/10/Chapter-2-National-Accounts.xlsx',
    5:'https://www.knbs.or.ke/wp-content/uploads/2026/10/Chapter-5-Public-Finance.xlsx',
    7:'https://www.knbs.or.ke/wp-content/uploads/2026/10/Chapter-7-Agriculture.xlsx',
    8:'https://www.knbs.or.ke/wp-content/uploads/2026/10/Chapter-8-Environment-and-Natural-Resources.xlsx',
    9:'https://www.knbs.or.ke/wp-content/uploads/2026/10/Chapter-9-Energy-Sector.xlsx',
    10:'https://www.knbs.or.ke/wp-content/uploads/2026/10/Chapter-10-Manufacturing-Sector.xlsx',
    13:'https://www.knbs.or.ke/wp-content/uploads/2026/10/Chapter-13-Transportation-and-Storage.xlsx',
    14:'https://www.knbs.or.ke/wp-content/uploads/2026/10/Chapter-14-Information-and-Communication-Technology.xlsx',
    16:'https://www.knbs.or.ke/wp-content/uploads/2026/10/Chapter-16-Health-and-Vital-Statistics.xlsx',
    18:'https://www.knbs.or.ke/wp-content/uploads/2026/10/Chapter-18-Social-Economic-Inclusion.xlsx',
}
knbs='肯尼亚国家统计局（KNBS）'
sheets={}
def table(ch,i):
    if ch not in sheets:
        url=workbooks[ch]
        file='c'+str(ch)+'.xlsx'
        src('c'+str(ch),knbs,'Economic Survey 2026 · '+url.split('/')[-1][:-5].replace('-',' '),url,
            '2026 年经济调查，2026-10 工作簿',file,'注明 KNBS 和原数据提供机构，仅收录全国汇总事实，不附原始表格。')
        sheets[ch]=openpyxl.load_workbook(CACHE/file,read_only=True,data_only=True)
    sheet=sheets[ch].worksheets[i]
    return sheet.title.strip(),list(sheet.iter_rows(max_row=100,max_col=35,values_only=True))

def block(ch,i,d,entries,first,u,note,rotation=False,step=1,fy=False):
    title,a=table(ch,i)
    for ix,n,*meta in entries:
        unit=meta[0] if meta else u
        domain=meta[1] if len(meta)>1 else d
        positions=[first-1+j*step for j in range(6 if fy else 5)]
        values=[a[pos][ix-1] if rotation else a[ix-1][pos] for pos in positions]
        if not all(type(v) in (float,int) for v in values):raise ValueError((ch,i,ix,values))
        new=[round(v,3) for v in values]
        loc=title+' · '+(openpyxl.utils.get_column_letter(ix)+' 列' if rotation else '第 '+str(ix)+' 行')
        add(domain,'c'+str(ch),n,unit,loc,new,note+('按结束年份展示，2025/26 为暂定或预计数。' if fy else '2025 年为暂定值。'),
            '7 月至次年 6 月（结束年）' if fy else '自然年','财政年度统计与估算' if fy else '公开统计')
m='百万肯尼亚先令'
real='按 2016 年不变价。'
block(2,2,11,[(4,'农林渔业实际增加值',m,9),(5,'种植业实际增加值',m,9),(6,'畜牧业实际增加值',m,9),
 (9,'渔业养殖实际增加值',m,9),(11,'制造业实际增加值',m,8),(12,'食品饮料烟草制造实际增加值',m,8),
 (13,'其他制造与维修安装实际增加值',m,8),(14,'供电实际增加值',m,7),(15,'给排水及废物处理实际增加值',m,1),
 (16,'建筑业实际增加值'),(17,'批发零售和维修实际增加值'),(18,'运输仓储实际增加值'),(19,'陆上运输实际增加值',m,4),
 (20,'航空及辅助服务实际增加值',m,6),(21,'其他运输及邮政快递实际增加值'),(22,'住宿和餐饮实际增加值'),
 (23,'信息通信实际增加值',m,12),(24,'电信实际增加值',m,12),(26,'金融保险实际增加值'),
 (33,'教育实际增加值',m,14),(37,'卫生与社会工作实际增加值',m,14),(42,'经济活动增加值合计'),(43,'生产税减补贴'),(44,'市场价格实际国内生产总值')],8,m,real+'行业分项与合计有重叠。')
block(2,9,11,[(4,'政府最终消费'),(5,'私人最终消费'),(6,'服务家庭的非营利机构最终消费'),(7,'固定资本形成总额'),(8,'存货变化'),
 (9,'国内支出总计'),(10,'货物及服务实际出口',m,10),(11,'货物及服务实际进口',m,10),(12,'支出法统计差异')],8,m,real+'货物和服务合计，进口以正值列出，计算国内生产总值时扣除。')
block(5,0,11,[(4,'国家政府收入'),(5,'国家政府费用'),(8,'国家政府运营余额'),(9,'国家政府非金融资产取得额'),(10,'国家政府净贷出或净借入')],7,m,'国家政府当期金额。费用不含取得非金融资产。',fy=True)
block(5,7,11,[(9,'国家政府防务职能支出',m,13),(16,'国家政府交通职能支出'),(19,'国家政府环境保护支出',m,1),
 (20,'国家政府住房和社区服务支出',m,14),(21,'国家政府卫生支出',m,14),(27,'国家政府教育支出',m,14),(33,'国家政府社会保护支出',m,14),
 (34,'国家政府职能支出合计')],19,m,'据财政部政府职能分类，取经常和发展两账户合计。',step=3,fy=True)
block(7,5,9,[(4,'玉米估计产量'),(5,'豆类估计产量'),(6,'马铃薯估计产量','百万吨'),(7,'高粱估计产量'),(8,'粟类估计产量')],9,'百万袋','农业主管部门估计。谷豆每袋重 90 千克，马铃薯另按吨。')
block(7,10,9,[(2,'小麦产量'),(3,'小麦进口量','千吨',10)],10,'千吨','分别读取生产、进口两列，原表 2022 年合计与分项不符，未采合计。',True)
block(8,2,1,[(4,'持证地表水取水量'),(5,'持证地下水取水量'),(6,'持证取水量合计')],8,'百万立方米','按水资源管理机构许可统计，不能视为住户消费量。')
block(8,3,1,[(5,'全国改良水源可及率'),(8,'享有卫生设施或厕所的家庭占比'),(9,'无收益水占比')],3,'%','供水监管和年度状况报告。改良水源指标更改过名称，跨期比较谨慎。')
block(9,7,7,[(2,'水力发电量'),(6,'燃油发电量'),(7,'地热发电量'),(8,'热电联产发电量'),(9,'风力发电量'),(10,'太阳能发电量'),(11,'电力进口量'),(12,'发电与进口总量')],12,'吉瓦时','按 Kenya Power 等机构数据。发电量按原表能源分类，进口另列。',True)
block(9,10,7,[(4,'家庭和小型商业用电'),(5,'大中型工商用电'),(7,'街道照明用电'),(8,'农村电气化用电'),(9,'国内用电需求总量'),(10,'电力出口量')],8,'吉瓦时','按电力需求分类，所选分项未穷尽全部用途。')
block(10,4,8,[(2,'水泥产量'),(3,'水泥进口量','千吨',10),(4,'水泥消费和库存合计'),(7,'水泥出口量','千吨',10)],11,'千吨','贸易量不含非正式跨境贸易。消费和库存合列。',True)

block(13,0,11,[(4,'道路运输产出额',m,4),(5,'铁路运输产出额',m,3),(6,'水路运输产出额',m,5),(7,'航空运输产出额',m,6),(10,'邮政快递产出额',m,12)],
    8,m,'当期价格行业总产出，未扣除中间投入。')
block(13,3,4,[(4,'新登记轿车'),(5,'新登记旅行车'),(7,'新登记卡车'),(8,'新登记客车'),(9,'新登记小巴'),(13,'新登记机动车（不含摩托）'),
 (14,'新登记摩托与轻便摩托'),(15,'新登记三轮车'),(16,'摩托及三轮车登记合计'),(17,'车辆新增登记合计')],8,'辆','国家交通安全局新登记车辆口径。')
block(13,5,4,[(4,'报告道路事故','起'),(5,'道路事故伤亡人数'),(7,'道路事故死亡人数'),(8,'道路事故重伤人数'),(9,'道路事故轻伤人数')],8,'人','警方交通部门登记，未按行车里程调整。')
for sh,offset,n,first in [(7,0,'米轨铁路',9),(8,1,'标准轨铁路',7)]:
    block(13,sh,3,[(j+offset,n+label,u) for j,label,u in [
        (4,'货运量','千吨'),(5,'货运周转量','百万吨公里'),(6,'货运收入',m),(9,'客运量','千人次'),(10,'客运周转量','百万人公里'),(11,'客运收入',m)]],
        first,m,'肯尼亚铁路公司。原表分别记录运输量、周转量、当期收入。')
block(13,12,6,[(7,'国内航班旅客吞吐量')],54,'千人次','肯尼亚机场管理局商业航空，国内抵离合计。',True,step=8)
for r,n in [(55,'国际到达旅客'),(56,'国际出发旅客'),(59,'商业航空旅客吞吐总量')]:
    block(13,12,6,[(7,n)],r,'千人次',f'机场管理局商业航空全国合计，自第 {r} 行起每八行读取。总量包括过境人次。',True,step=8)
for r,n in [(23,'商业航空卸载货物'),(24,'商业航空装载货物'),(25,'商业航空货物总量')]:
    block(13,13,6,[(6,n)],r,'吨',f'机场管理局，不含邮件。自第 {r} 行起每三行读取。',True,step=3)
block(14,4,12,[(7,'无线互联网订阅'),(11,'有线互联网订阅'),(13,'其中固定光纤订阅'),(15,'互联网订阅合计')],8,'个','通信管理局登记，按订阅而非人数计算。')
block(16,19,2,[(8,'出生登记人数')],9,'人','按民事登记部门性别表合计，另与报告正文核对。',True)
block(16,24,2,[(8,'死亡登记人数')],7,'人','按民事登记部门性别表合计，存在漏登。',True)
block(16,26,2,[(4,'出生登记完整率'),(7,'死亡登记完整率')],9,'%','按登记量占预计人数的比例。只提取原表完整率。',True)
block(18,14,14,[(2,'饥饿安全网女性代领家庭'),(3,'饥饿安全网男性代领家庭'),(4,'饥饿安全网受益家庭总数'),(6,'饥饿安全网拨付额',m)],9,'户','国家干旱管理局，按代表家庭领取补助的人员性别统计。',True,fy=True)

src('econ',knbs,'Economic Survey 2026','https://www.knbs.or.ke/wp-content/uploads/2026/04/2026-Economic-Survey.pdf','2026-04，报告正文')
src('pop',knbs,'Economic Survey 2026 · Popular version','https://www.knbs.or.ke/wp-content/uploads/2026/04/2026-Economic-Survey-Popular-version.pdf','2026-04 简版')
for d,n,u,vals in [
 (2,'统计局人口推计','百万人',[49.7,50.6,51.5,52.4,53.3]),
 (11,'当期市场价格国内生产总值',m,[12027661.5,13489641.5,15033610,16232294.8,17577557.2]),
 (10,'贸易差额',m,[-1375688,-1617630.2,-1604057.7,-1593957.4,-1653543.1]),
 (10,'经常项目差额',m,[-553153.1,-566558.6,-423348.4,-285459.3,-373331.9]),
 (9,'上市咖啡产量','千吨',[28.2,41.9,32.4,44.9,41.6]),(9,'上市茶叶产量','千吨',[537.8,535,570.3,598.5,550.4])]:
    add(d,'pop',n,u,'简版第 25 页 · Annex 1',vals,'沿用统计局简版附录精度。人口为推计，货币金额按当期价格，农产品仅列进入市场部分。')

src('lei',knbs,'Kenya Leading Economic Indicators · September 2026','https://www.knbs.or.ke/wp-content/uploads/2026/11/Kenya-Leading-Economic-Indicators-September-2026.pdf','2026 年 9 月数据，11 月版','lea.pdf')
with fitz.open(CACHE/'lea.pdf') as pdf:
    def monthly(page,cols):
        s=' '.join(pdf[page-1].get_text().split())
        pat=r'(?:January|February|March|April|May|June|July|August|September)'+(r'\s+([\d,.]+)'*cols)
        return [[float(v.replace(',','')) for v in row] for row in re.findall(pat,s)]
    trade=monthly(27,6)
    sg=monthly(49,8)
    mg=monthly(51,6)
    power=monthly(34,7)
if (len(trade),len(sg),len(mg),len(power))!=(27,9,9,9):raise ValueError('monthly parsing')
for i,name in enumerate(['本国产品出口额','再出口额','货物出口总额','货物进口总额','货物贸易总额','本地使用进口额']):
    vals=[round(sum(r[i] for r in trade[j:j+9]),2) for j in [0,9,18]]
    add(10,'lei',name+'（前三季度）',m,'表 12 · 第 24 页',vals,'税务局月报，不含电力和非正式跨境贸易。按当期价格，2026 年暂定。','1 至 9 月','逐月合计',2024)
for rows,ix,ix2,loc,n,u in [(sg,0,2,'19(d)','标准轨铁路客运量','人次'),(sg,4,6,'19(d)','标准轨铁路货运量','吨'),(mg,2,4,'19(f)','米轨铁路货运量','吨')]:
    vals=[int(sum(r[i] for r in rows)) for i in [ix,ix2]]
    add(3,'lei',n+'（前三季度）',u,'表 '+loc+' · 各月运输量',vals,'同表对齐前三季度，保留月报计量单位。2026 年暂定。','1 至 9 月','逐月合计',2025)
for i,n in [(0,'水力'),(1,'地热'),(2,'火力'),(3,'风力'),(4,'太阳能'),(6,'本地总')]:
    add(7,'lei',n+'发电量（前三季度）','吉瓦时','表 15(a) · 第 31 页',{2026:round(sum(r[i] for r in power),2)},'国内发电，不含进口。原表百万千瓦时与吉瓦时等值。暂定。','1 至 9 月','逐月合计')
src('ndma','肯尼亚国家干旱管理局（NDMA）','Cash transfers to households in 8 arid counties','https://ndma.go.ke/wp-content/uploads/2025/09/Statement-on-disbursement-of-cash-transfers-to-8-ASAL-counties.pdf','2025-09-02','ndma.pdf')
for n,u,v in [('本批抗旱补助覆盖家庭','户',109072),('本批抗旱补助每户月额','肯尼亚先令',2700),('本批抗旱补助拨付总额','肯尼亚先令',294494400)]:
    add(14,'ndma',n,u,'通报第 1 页',{2025:v},'八个干旱县的该批政府拨付款。未核实每户取款。','9 月 2 日通报','行政记录')
src('water','世界银行（项目 P117635）','Kenya Water Security and Climate Resilience Project · Completion and Results','https://documents1.worldbank.org/curated/en/099122425102515384/pdf/BOSIB-24e62aba-6021-41bf-82e8-bc2d425ba9ef.pdf','2025 年 12 月项目完成报告')
for n,v in [('水安全项目受益总人数',158791),('灌排改善受益农民',8142),('防洪项目覆盖人口',66700),('农业推广及培训等覆盖人口',34320),('项目供水接入人口',18000),('流域管理受益人数',31058)]:
    add(15,'water',n,'人','附件 1 · PDF 第 34 页 · Direct project beneficiaries 结项复核说明',{2025:v},
        '结项复核所列项目覆盖人数，取 11 月说明，不使用 5 月较早记录。分项未列机构培训人员。','截至 11 月 2 日','项目成果')

def finish():
    data=json.dumps(dict(sources=sources,series=series),ensure_ascii=False,indent=2)+'\n'
    path=ROOT/'facts.json'
    if path.is_file() and path.read_bytes()!=data.encode():
        raise ValueError('Facts differ. Review input vintage before replacing the prior snapshot.')
    path.write_bytes(data.encode())
    print(len(sources),len(series),sum(len(s['values']) for s in series))

finish()

