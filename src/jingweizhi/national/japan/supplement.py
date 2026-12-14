"""Audited, table-specific mappings for Japan. Never roll dates by index alone."""
from src.jingweizhi.geography.regions import ROOT,OUT,digest,writecsv,dump
from src.jingweizhi.sources.acquire import soup
from functools import lru_cache
from openpyxl.utils import get_column_letter
import json,re,csv,openpyxl,xlrd,itertools,unicodedata
FY='日本财年'
CY='自然年'
END='财年末'
@lru_cache(maxsize=42)
def book(k):return openpyxl.load_workbook(ROOT/k,data_only=True)
def meta(k):return json.loads((ROOT/(k+'.meta')).read_bytes())
def sheet(k):return book(k+'.xlsx').active
def normalize(t):return re.sub(r'\s','',unicodedata.normalize('NFKC',str(t)))
def register(S,k,title,org='日本总务省统计局',license='日本政府公开统计，按原表署名。本项目整理、翻译和换算。'):
 m=meta(k)
 assert m['sha256']==digest(ROOT/k)
 S[k]=dict(url=m['url'],time=m['retrieved'],sha256=m['sha256'],org=org,title=title,license=license)
def extend(S,rows):
 def use(k):
  ws=sheet(k);key=k+'.xlsx'
  if key not in S:
   title=('日本的统计 2026' if k.startswith('n26') else '统计年鉴 第'+(k[1:3] if k.startswith('y') else '76')+'回')+' · '+str(ws['A1'].value).strip()
   register(S,key,title)
  return ws
 def add(k,domain,name,unit,y,cell,period=CY,kind='原表',v=None):
  if v is None:v=use(k)[cell].value;k+='.xlsx'
  assert type(v) in (int,float) and 2021<=y<=2026,(k,name,y,cell,v)
  rows.append([domain,name,unit,int(y),period,v,k,cell,kind])
 def col(k,rs,dom,items,period=CY):
  ws=use(k)
  for r in rs:
   y=ws[f'B{r}'].value
   for spec in items.split():
    c,name,u=spec.split('/')
    add(k,dom,name,u,y,c+str(r),period)
 col('02160',range(54,58),2,'C/出生数·日本人/人 D/死亡数·日本人/人 E/自然增减·日本人/人 G/结婚登记/对 H/离婚登记/对')
 col('1901a',range(41,46),2,'E/劳动力人口/万人 F/就业人数/万人 G/就业率·15岁以上/% H/完全失业人数/万人 I/完全失业率/% J/非劳动力人口/万人','年平均')
 for k in ['y7402100','02100']:
  ws=use(k)
  for c in 'DEF':add(k,2,'在留外国人','人',ws[c+'5'].value,c+'7','年末')
 col('1307a',range(14,18),3,'C/铁路客运营业里程/公里',END)
 col('1307a',range(14,18),3,'H/定期票旅客量/百万人次 I/非定期票旅客量/百万人次 E/定期票旅客周转量/百万人公里 F/非定期票旅客周转量/百万人公里',FY)
 col('13030',range(14,18),4,'D/营业货车运量/百万吨 G/自用货车运量/百万吨 K/营业货车周转量/百万吨公里',FY)
 col('13060',range(11,16),4,'C/新车注册量·登记汽车/辆 D/新注册普通乘用车/辆 E/新注册小型乘用车/辆')
 for k in ['y7413040','13040']:
  s=use(k)
  for c in 'DF':
   y=int(re.search(r'20\d\d',s[c+'6'].value)[0])
   for r,title in [(10,'谷物'),(11,'蔬菜水果'),(13,'畜产品'),(14,'水产品'),(15,'木材'),(19,'砂石'),(21,'钢铁'),(24,'运输机械'),(27,'水泥'),(38,'纸及纸浆'),(40,'加工食品'),(42,'日用品')]:
    add(k,4,'公路货运·'+title,'千吨',y,c+str(r),FY)
 col('13090',range(14,17),5,'C/日本籍百总吨以上钢船·不含渔杂船/艘 D/日本籍钢船总吨·同口径/千总吨','6月30日')
 for k,rs in [('y7311070',[14]),('y7411070',[12]),('11070',[12,13,14])]:
  col(k,rs,7,'D/原油进口量/千立方米 E/原油处理量/千立方米',FY)
 col('11090',range(16,20),7,'C/国内天然气产量/百万立方米',FY)
 energy='C/发电量合计/GWh D/水电发电量/GWh E/火力发电量/GWh F/核电发电量/GWh G/风电发电量/GWh H/光伏发电量/GWh I/地热发电量/GWh'
 col('y7311130',[15],7,energy,FY)
 col('11130',range(13,16),7,energy,FY)
 col('11170',range(15,19),7,'C/用电需求总量/GWh D/电力事业者用电需求/GWh',FY)
 col('11180',range(28,32),7,'C/城市燃气生产及购入/PJ F/城市燃气销售量/PJ G/家庭用城市燃气/PJ I/工业用城市燃气/PJ',FY)
 col('y7409060',[12],8,'G/电解铜产量/千吨 K/锌产量/千吨')
 col('y7509050',[12],8,'G/电解铜产量/千吨 K/锌产量/千吨')
 col('09050',range(12,15),8,'G/电解铜产量/千吨 K/锌产量/千吨')
 col('09120',range(11,15),8,'C/药品生产额/百万日元 D/医疗用药品生产额/百万日元')
 for prefix in ['y73','y74','y75','']:
  for table,labels in [('09090',[('B','土木建設機械','工程机械产量','台'),('B','プレイバックロボット','示教再现型机器人产量','台'),('B','金属工作機械','金属切削机床产量','台'),('M','パーソナルコンピュータ','个人电脑产量','千台'),('M','リチウムイオン蓄電池(車載用)','车用锂离子电池产量','千个'),('M','乗用車','乘用车产量','千辆')]),('09100',[('B','セメント','水泥产量','千吨')])]:
   k=prefix+table;ws=use(k)
   for l,ja,title,u in labels:
    r=next(c.row for c in ws[l] if normalize(c.value)==ja)
    for c in ('HI' if l=='B' else 'ST'):
     y=next(cell.value for cell in ws[c][:10] if str(cell.value) in ['2021','2022','2023','2024','2025'])
     add(k,8,title,u,y,c+str(r))
 sectors='制造业合计 食品 饮料烟草饲料 纺织 木材制品 家具装具 纸浆与纸 印刷 化学工业 石油煤炭制品 塑料 橡胶 皮革毛皮 窑业土石 钢铁 有色金属 金属制品 通用机械 生产机械 业务机械 电子元件与电路 电气机械 信息通信设备 运输设备 其他制造'.split()
 for year,k in [(2022,'y7409030'),(2023,'y7509030'),(2024,'09030')]:
  s=use(k)
  assert '製造業' in s['A1'].value and '総数' in s['A9'].value,(k,s['A1'].value)
  for i,sector in enumerate(sectors,9):
   for c,n,u in [('D','事业所','处'),('E','从业人员','人'),('F','出货额等','百万日元'),('G','增加值','百万日元')]:
    add(k,8,sector+'·'+n,u,year if c in 'DE' else year-1,c+str(i),'6月1日' if c in 'DE' else '自然年','年鉴调查时点' if c in 'DE' else '年鉴·前一日历年实绩')
 col('08110',range(10,14),9,'C/生乳产量/吨 F/鸡蛋产量/吨')
 col('08290',range(13,17),9,'C/渔业生产量/吨 D/海洋渔业生产量/吨 I/海水养殖产量/吨 J/内水渔业生产量/吨')
 add('y7411190',9,'上水道实际供水人口','千人',2021,'G10',END)
 col('05060',range(12,16),11,'C/中央政府债务余额/十亿日元 D/国债余额/十亿日元 I/借款余额/十亿日元',END)
 col('2004a',range(16,21),11,'C/居民消费价格指数/2020=100 D/扣除生鲜食品的消费价格指数/2020=100 F/食品消费价格指数/2020=100 J/光热及水费价格指数/2020=100')
 for y,c in enumerate('DEF',2022):
  for r,n in [(12,'民间最终消费支出'),(13,'政府最终消费支出'),(14,'资本形成总额'),(17,'民间企业设备投资'),(18,'公共固定资本形成'),(22,'货物服务净出口')]:add('0301a',11,n,'十亿日元',y,c+str(r))
  add('0301b',11,'实际GDP·2020年链式价格','十亿日元',y,c+'25')
  add('0301b',11,'实际GDP增长率','%',y,c+'27')
 for y in range(2022,2027):
  status='决算' if y<2025 else '补正预算' if y==2025 else '初始预算'
  for domain,name,key,loc,old in [(11,'一般会计支出','0503b','C13','D8'),(11,'社会保障支出','0503b','D13','E8'),(12,'文教科学振兴支出','0503b','L13','D18'),(11,'国债费','0503b','H23','J18'),(13,'一般会计防卫相关经费','0503b','L23','E28'),(11,'一般会计收入','0503a','D14','D7'),(11,'税收和印花收入','0503a','E14','E7')]:
   c=loc[0]+str(int(loc[1:])+y-2023)
   if y==2022:key='n26-6' if key=='0503b' else 'n26-4';c=old
   add(key,domain,name+'·'+status,'十亿日元',y,c,FY,status)
 for y,c in enumerate('DEFGH',2021):
  for r,n in [(11,'专利申请'),(12,'本国申请人专利申请'),(13,'外国申请人专利申请'),(25,'专利注册')]:add('1802a',12,n,'件',y,c+str(r))
 for k,rs in [('y7412050',[12,13]),('12050',[11,12,13])]:
  col(k,rs,12,'C/固定电话用户/千户 E/光纤入户合约/千份 '+('J' if k.startswith('y') else 'K')+'/移动电话合约/千份',END)
 col('12050',[11,12,13],12,'J/第五代移动通信合约/千份',END)
 col('y741801a',[31],12,'C/内部研发支出/百万日元 D/企业内部研发支出/百万日元',FY)
 for prefix,rs in [('y74',[11,12]),('',[11,12,13])]:
  col(prefix+'25130',rs,12,'C/大学数量/所 D/大学教师/人 G/大学学生/人','5月1日')
  col(prefix+'25140',rs,12,'D/研究生/人 E/硕士课程学生/人 F/博士课程学生/人','5月1日')
 col('24140',[12,13],14,'C/医师/人 D/每十万人医师/人 F/牙医/人 H/药剂师/人','年末')
 col('29040',range(11,15),14,'D/火灾件数/起 F/火灾受灾家庭/户 H/火灾死亡/人 I/火灾受伤/人')
 col('0612b',range(15,18),15,'D/多边出资·联合国机构/百万美元 E/多边出资·世界银行集团/百万美元 F/多边出资·区域开发银行/百万美元 H/多边出资占ODA/%')
 food(S,add)
 commerce(S,add)
 geography(S,add)


def food(S,add):
 k='foodself.xls'
 register(S,k,'食料自給率の推移 · 2025年度概算','日本农林水产省')
 s=xlrd.open_workbook(str(ROOT/k)).sheet_by_index(0)
 assert str(s.cell_value(3,63)).startswith('7年度')
 for y in range(2021,2026):
  for r,n in [(6,'大米'),(7,'小麦'),(8,'大麦与裸麦'),(9,'薯类'),(13,'大豆'),(15,'蔬菜'),(16,'水果'),(19,'肉类·鲸肉除外'),(21,'牛肉'),(23,'猪肉'),(25,'鸡肉'),(27,'鸡蛋'),(29,'牛奶及乳制品'),(31,'鱼贝类'),(33,'海藻'),(34,'糖类'),(35,'油脂'),(38,'全部谷物·含饲料'),(39,'主食用谷物'),(40,'供给热量'),(41,'生产额'),(42,'摄入热量'),(43,'饲料')]:
   j=59+y-2021
   v=s.cell_value(r-1,j)
   if type(v)==str and r==42:continue
   name=('粮食自给率·' if r in [40,41,42] else '自给率·')+n
   add(k,9,name,'%',y,get_column_letter(j+1)+str(r),FY,'概算' if y==2025 else '原表',v=v)
 k='food25.xlsx'
 register(S,k,'食料需給表 · 2025、2024年度','日本农林水产省')
 for wi,y in enumerate([2025,2024]):
  s=book(k).worksheets[wi]
  for r,n in [(13,'谷物'),(15,'大米'),(18,'小麦'),(28,'豆类'),(29,'大豆'),(31,'蔬菜'),(34,'水果'),(38,'肉类'),(44,'鸡蛋'),(45,'乳制品'),(59,'鱼贝类'),(64,'海藻'),(70,'油脂')]:
   for col,m in [('E','生产'),('F','进口'),('G','出口'),('I','国内消费去向'),('V','供给热量')]:
    cell=col+str(r);v=s[cell].value
    if type(v) in [float,int]:
     add(k,9,'平衡表·'+n+'·'+m,'千卡/人日' if col=='V' else '千吨',y,s.title.strip()+'!'+cell,FY,'概算' if wi==0 else '原表',v)
def commerce(S,add):
 def read(k,title):
  register(S,k,title,'日本财务省关税局')
  return [[x.strip() for x in row] for row in csv.reader((ROOT/k).read_text('cp932').splitlines())]
 rows=[];data=[];values={}
 for n in range(1,10):
  k=f'd42ca00{n}.csv'
  table=read(k,'貿易統計 地域・国別輸出入額 年別表 '+str(n))
  for y in range(2021,2026):
   row=table[y-1979+4];assert int(row[0])==y
   for c in range(3,len(row),2):
    area=table[3][c];code=table[2][c].split('-')[-1]
    if code in ('105','106','108','129'):continue
    assert area not in ['CHINA','TAIWAN','HG KONG','MACAO']
    ex,im=map(int,row[c:c+2]);values[code,y]=(ex,im)
    if not ex and not im:continue
    rows.append(dict(partner=code,label=area,year=y,exports_kJPY=ex,imports_kJPY=im,source=k,column=get_column_letter(c+1),row=y-1979+5))
    if code in ('304','117','103','143'):
     name={'304':'美国','117':'菲律宾','103':'韩国','143':'以色列'}[code]
     for d,text in enumerate(['对'+name+'出口','自'+name+'进口']):
      add(k,10,text,'千日元',y,get_column_letter(c+d+1)+str(y-1979+5),CY,'确定值',[ex,im][d])
 print('partner series',len(rows))
 writecsv(OUT/'jp_trade_partners.csv',rows)
 sums={}
 for c,d in [('5','出口'),('6','进口')]:
  for region,name in [('',None),('001','美国'),('005','韩国')]:
   k='d'+c+('2ca'+region if region else '1ca')+'.csv'
   tab=read(k,'貿易統計 主要商品別 '+d+' · '+(name or '全世界'))
   groups=[i for i,x in enumerate(tab[2]) if re.match('[０-９]',x)]
   assert len(groups)==9,(k,groups)
   for row in tab[-5:]:
    y=int(row[0]);assert 2021<=y<=2025
    total=int(row[1]);assert total==sum(int(row[i+1]) for i in groups)
    if region:assert total==values[{'001':'304','005':'103'}[region],y][int(c)-5]
    else:sums[d,y]=total
    for i,title in zip(groups,['食品','原料','矿物燃料','化工品','原料制品','通用机械','电气设备','运输设备','其他']):
     assert tab[5][i+1]=='金額'
     loc=get_column_letter(i+2)+str(tab.index(row)+1)
     v=int(row[i+1])
     data.append(dict(partner=name or '世界',direction=d,category=title,year=y,value_kJPY=v,source=k,cell=loc))
     if not region:add(k,10,'商品'+d+'·'+title,'千日元',y,loc,CY,'确定值',v)
 writecsv(OUT/'jp_trade_goods.csv',data)
 k='d41ma.csv'
 tab=read(k,'貿易統計 世界 輸出入総額 月別表')
 monthly=[]
 for i,r in enumerate(tab[4:],5):
  y,m=map(int,r[0].split('/'))
  if y<2021 or (y,m)>(2026,10):continue
  ex,im=map(int,r[1:3])
  assert min(ex,im)>0
  monthly.append(dict(year=y,month=m,exports_kJPY=ex,imports_kJPY=im,status='确定' if y<2026 else ('进出口确报' if m<10 else '出口确报 · 进口九位码速报'),source=k,row=i))
 for y in range(2021,2026):
  for n,col in [('出口','exports_kJPY'),('进口','imports_kJPY')]:
   assert sum(r[col] for r in monthly if r['year']==y)==sums[n,y]
 writecsv(OUT/'jp_trade_monthly.csv',monthly)
 (OUT/'trade.js').write_text('const TRADE='+dump(dict(partners=rows,goods=data,monthly=monthly))+';',encoding='utf8')
def geography(S,add):
 features=[]
 for k,group,year in [('01040','湖泊',2026),('01060','河流',2025),('01050','山地',None)]:
  s=sheet(k);register(S,k+'.xlsx','统计年鉴 第76回 · '+str(s['A1'].value))
  for i in range(8,s.max_row):
   if type(s[f'A{i}'].value)!=int:continue
   area=s[f'D{i}'].value if group!='山地' else None
   length=s[f'E{i}'].value if group=='河流' else None
   height=s[f'E{i}'].value if group=='山地' else None
   features.append(dict(category=group,ja=s[f'B{i}'].value,en=s[f'C{i}'].value,year=year,area_km2=area,length_km=length,elevation_m=height,source=k+'.xlsx',row=i))
 writecsv(OUT/'jp_physical.csv',features)
 (OUT/'physical.js').write_text('const PHYSICAL='+dump(features)+';',encoding='utf8')
 for key,r,name,unit,v in [('01040',8,'琵琶湖面积','km²','D'),('01060',9,'利根川流域面积','km²','D'),('01060',11,'信浓川干流长度','公里','E')]:
  add(key,1,name,unit,2026 if key=='01040' else 2025,v+str(r),'4月1日' if key=='01040' else '4月30日')
def weather(S,areas):
 observations=[]
 for code,place in sorted(areas.items()):
  k='jma'+code[3:];pars=soup(k)
  heading=pars.select_one('h3').get_text(strip=True)
  assert heading.startswith(place['station']+'（'),(code,heading)
  register(S,k,heading,'日本气象厅')
  for tr in pars.select('tr'):
   row=[x.get_text(strip=True) for x in tr.select('td,th')]
   if not row or row[0] not in ['2021','2022','2023','2024','2025']:continue
   assert len(row)==28
   rec=dict(code=code,station=place['station'],year=int(row[0]),source=k)
   flags=[]
   for name,c in [('rain_mm',3),('wettest_day_mm',4),('mean_c',7),('max_c',10),('min_c',11),('sun_h',19)]:
    raw=row[c];m=re.fullmatch(r'(-?\d+(?:\.\d+)?)\s*([)\]]?)',raw)
    rec[name]=float(m[1]) if m and not m[2] else None
    if rec[name] is None:flags.append(name+'='+raw)
   rec['flag']=' | '.join(flags)
   observations.append(rec)
 assert len(observations)==235,len(observations)
 writecsv(OUT/'jp_climate.csv',observations)
 (OUT/'climate.js').write_text('const CLIMATE='+dump(observations)+';',encoding='utf8')
 print('climate',len(observations),sum(bool(r['flag']) for r in observations))

