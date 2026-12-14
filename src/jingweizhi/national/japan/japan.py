from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from src.jingweizhi.national.japan.cells import *
from functools import lru_cache
import sqlite3,csv,shutil,fitz,shapely as sh
from shapely.geometry import shape,mapping
from src.jingweizhi.national.japan.supplement import extend,weather
from src.jingweizhi.national.japan.transport import extend_transport
from src.jingweizhi.national.japan.history_jp import public_series,cases
from src.jingweizhi.national.japan.japan_extension import expand
from src.jingweizhi.national.japan.japan_latest import latest as latest_facts
from src.jingweizhi.national.japan.japan_catalog import catalogue
from src.jingweizhi.geography.geonames_local import names

def build(output=None):
 from .cells import sheet as read_sheet
 sheet=lru_cache(None)(read_sheet)
 out=Path(output) if output is not None else WORKSPACE_ROOT/'atlas'
 def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
 def doc(k):return ' '.join(BeautifulSoup((root/k).read_bytes(),'html.parser').stripped_strings)
 S = {}
 rows = []
 def register(k):
  if k in S:return
  if k=='mofa':
   S[k]=dict(url=extra[k],time=None,sha256=None,org='日本外务省',license='网页人工核读，未缓存原文',title='2025 年 ODA 暂定值，第 1 点');return
  a=json.loads((root/(k+'.json')).read_bytes())
  assert hashlib.sha256((root/k).read_bytes()).hexdigest()==a['sha256']
  org,title={'mod':('日本防卫省','2026 年防卫白皮书 II-2-4-1'),'maff':('日本农林水产省','2025 财年粮食自给率'),'pref':('Natural Earth','1:1000 万一级行政区'),'customs':('日本财务省','历年进出口总额，确定值'),'final':('日本总务省统计局','2025 国势调查基本统计 · 结果概要')}.get(k,('日本总务省统计局',''))
  if k in ['truck','truckkm','train','air','shipsummary']:
   org='日本国土交通省'
   title=dict(truck='自動車輸送統計年報 2-1',truckkm='自動車輸送統計年報 2-2',train='鉄道輸送統計年報 表1–3',air='航空輸送統計年報',shipsummary='内航船舶輸送実績の概要')[k]+' FY2025'
  if not title:
   d=sheet(k);title='第'+(k[:2] if len(k)==7 else '76')+'回 · '+str(d['A1'])
   org+=' / '+next((str(v).strip()[:175] for c,v in d.items() if isinstance(v,str) and v.strip().startswith(('資料','Source:'))),'见表下注')
  S[k]=dict(**a,org=org,title=title,license='公有领域' if k=='pref' else '政府公开统计与事实摘录，原表机构与出处见链接，整理和换算由经纬志完成。')
 def add(domain,name,unit,y,k,cell,period='自然年',kind='原表',v=None):
  register(k)
  if v is None:v=sheet(k)[cell]
  assert type(v) in (float,int),(k,cell,v)
  rows.append([domain,name,unit,y,period,v,k,cell,kind])
 def series(k,start,end,items,period='自然年'):
  d=sheet(k)
  for r in range(start,end+1):
   y=d['B'+str(r)];assert 2021<=y<=2026
   for item in items.split():
    col,f,n,u=item.split('/')
    add(int(f),n,u,y,k,col+str(r),period)
 fy='日本财年'
 series('13020',12,15,'C/4/公路货运量/千吨 D/3/铁路货运量/千吨 E/5/沿海货运量/千吨 F/6/国内定期航空货邮等/千吨 H/3/铁路客运量/百万人次',fy)
 series('13020',18,21,'C/4/公路货运周转量/百万吨公里 D/3/铁路货运周转量/百万吨公里 E/5/沿海货运周转量/百万吨公里 F/6/国内定期航空货邮等周转量/百万吨公里 H/3/铁路旅客周转量/百万人公里',fy)
 series('13050',10,14,'C/4/汽车保有量/辆','财年末')
 series('13110',14,17,'C/6/国内定期航班客运量/千人次 E/6/国内定期航班货物/吨',fy)
 series('13110',32,35,'C/6/国际航空客运量/千人次 E/6/国际航空货物/吨',fy)
 series('13100',12,15,'D/5/营业用沿海货运量/千吨 H/5/自用沿海货运量/千吨',fy)
 series('11020',17,20,'C/7/一次能源国内供应/PJ D/7/国内产出/PJ E/7/进口能源/PJ H/7/煤炭供应/PJ',fy)
 series('02060',16,18,'E/2/未满15岁人口/千人 I/2/15至64岁人口/千人')
 series('02060',32,34,'J/2/65岁以上人口/千人')
 series('05010',30,35,'C/11/中央一般会计初始支出预算/十亿日元',fy)
 series('06070',19,23,'D/10/经常账户差额/亿日元 F/10/国际收支货物差额/亿日元 I/10/服务差额/亿日元')
 series('0612a',20,22,'E/15/ODA净支出/百万美元 F/15/双边ODA净支出/百万美元 J/15/多边机构出资等/百万美元')
 series('09160',12,16,'D/8/制造业生产指数/2020=100 I/8/电子元器件生产指数/2020=100 K/8/运输机械生产指数/2020=100')
 series('29010',17,20,'C/14/自然灾害受灾家庭/户 D/14/受灾人数/人 E/14/自然灾害损失/百万日元 J/14/住宅全毁/栋')
 series('29070',15,19,'C/4/道路交通事故/起 F/4/交通事故死亡/人')
 series('24120',11,14,'C/14/医院/所 G/14/急救告示医院/所')
 for k,a,b in [('7409040',12,14),('7509040',12,14),('09040',12,14)]:
  series(k,a,b,'C/8/生铁产量/吨 G/8/粗钢产量/吨')
 for k,a,b in [('7412060',10,12),('12060',8,10)]:
  series(k,a,b,'F/12/家庭智能手机持有率/% H/12/家庭电脑持有率/%','8月31日')
 for k,a,b in [('751801a',30,32),('1801a',30,32)]:
  series(k,a,b,'C/12/内部研发支出/百万日元 D/12/企业内部研发支出/百万日元',fy)
 for year,k,n in [(2021,'7413010',13),(2022,'7413010',14),(2023,'7513010',11),(2024,'13010',11)]:
  for col,title in zip('DEJ',['公路总延长','公路实际延长','未铺装道路']):add(4,title,'千公里',year,k,col+str(n),'年鉴年份')
 for y in range(2021,2025):
  for name,n in [('稻谷产量',11),('小麦产量',14),('大豆产量',17)]:
   add(9,name,'吨',y,'08080' if y>=2023 else '7408080',('F' if y%2 else 'H')+str(n if y>=2023 else {11:10,14:13,17:14}[n]))
 for y,c in enumerate('CDE',2022):add(11,'名义国内生产总值','十亿日元',y,'0303a',c+'18')
 for y,c in enumerate('FG',2022):add(9,'上水道实际供水人口','千人',y,'11190',c+'10','财年末')
 add(1,'国土面积','km²',2026,'01010','E10','4月1日')
 add(2,'普查人口速报','千人',2025,'02030','AE11','10月1日','速报')
 add(10,'矿物燃料进口','百万日元',2024,'06020','K9')
 add(10,'运输设备出口','百万日元',2024,'06010','M8')
 for r in BeautifulSoup((root/'customs').read_bytes(),'html.parser').select('tr'):
  a=list(r.stripped_strings)
  if len(a)==3 and a[0] in map(str,range(2021,2026)):
   for j,n in enumerate(['海关出口','海关进口'],1):add(10,n,'千日元',int(a[0]),'customs',a[0]+' · '+n,v=int(a[j].replace(',','')))
 for n,v in [('供给热量',37),('生产额',66),('摄入热量',45)]:
  assert str(v)+'％' in doc('maff')
  add(9,'粮食自给率·'+n,'%',2025,'maff','首段・'+n,fy,'概算',v)
 for n,s in [('整备计划对象经费·支出预算','8兆8,093億円'),('整备计划对象经费·合同额','8兆2,607億円')]:
  assert s in doc('mod')
  add(13,n,'亿日元',2026,'mod',s,fy,'预算',int(re.sub(r'\D','',s)))
 add(15,'ODA赠款等值','百万美元',2025,'mofa','正文第1点','自然年','暂定·人工转录',16217.98)
 pdf=fitz.open(stream=(root/'final').read_bytes(),filetype='pdf')
 pop = pdf[34].get_text()
 age = pdf[26].get_text()
 assert '122,972,528' in pop
 add(2,'普查人口','人',2025,'final','PDF 35 · 全国','10月1日','正式',122972528)
 register('pref')
 fs=[f for f in json.loads((root/'pref').read_bytes())['features'] if f['properties']['adm0_a3']=='JPN']
 areas={}
 for f in fs:
  a=f['properties'];code=a['iso_3166_2'];n=int(code[-2:])
  def val(k,c,r):return sheet(k)[c+str(r)]
  local=val('02030','B',11+n)
  assert local==val('08070','A',10+n)==val('29020','A',9+n)
  total=int(re.search(local+r'\s+([\d,]+)',pop)[1].replace(',',''))
  ages=age.split(local+'\n')[-1].split()
  elderly=float(ages[9]);assert 20<elderly<41
  size=val('01010','E' if n<=23 else 'K',10+n if n<=23 else n-14)
  crops=val('08070','C',10+n);affected=val('29020','D',9+n)
  areas[code]=f['properties']=dict(code=code,zh=a.get('name_zh') or local,ja=local,en=a['name'],population2025=total,over65pct2025=elderly,area2026=size,cropsHa2024=crops,affected2024=affected if type(affected)==int else None)
  f['geometry']=mapping(sh.orient_polygons(shape(f['geometry']).simplify(.008),exterior_cw=True))
  f.pop('bbox',None)
 assert len(areas)==47 and sum(v['population2025'] for v in areas.values())==122972528
 for k in ['08070','29020','13080','7513020']:register(k)
 for k,title,u in [('truck','公路货运量','千吨'),('truckkm','公路货运周转量','百万吨公里')]:
  for y in range(2021,2026):
   r=y-1999;assert int(sheet(k)['B'+str(r)])==y*1000000
   add(4,title,u,y,k,'C'+str(r),fy)
 train=openpyxl.load_workbook(io.BytesIO((root/'train').read_bytes()),data_only=True)
 for n,col,name,u in [(1,'D','铁路客运量','百万人次'),(1,'G','铁路旅客周转量','百万人公里'),(3,'D','铁路货运量','千吨'),(3,'G','铁路货运周转量','百万吨公里')]:
  ws=train.worksheets[n-1]
  for c in [chr(ord(col)-1),col]:
   add(3,name,u,ws[c+'4'].value,'train',f'表{n}!{c}5',fy,v=ws[c+'5'].value)
 ship=fitz.open(stream=(root/'shipsummary').read_bytes(),filetype='pdf')[0].get_text()
 for n,v in [('沿海货运量',297326),('沿海货运周转量',147574),('营业用沿海货运量',296153),('自用沿海货运量',1173)]:
  assert f'{v:,}' in ship
  add(5,n,'百万吨公里' if '周转' in n else '千吨',2025,'shipsummary','PDF 1 §1',fy,v=v)
 for n,v,t in [('国内定期航班客运量',112500,'11,250万人'),('国际航空客运量',23460,'2,346万人'),('国内定期航班货物',611585,'61万1,585トン'),('国际航空货物',1622386,'162万2,386トン')]:
  assert t in doc('air')
  add(6,n,'千人次' if '客运' in n else '吨',2025,'air',t,fy,'万人换算' if '客运' in n else '原表',v)
 for year in range(2021,2025):
  assert sheet('13080')['D'+str(year-2012)]==sheet('13020')['D'+str(year-2003)]
 for year in range(2021,2024):
  assert sheet('7513020')['E'+str(year-2002)]==sheet('13020')['E'+str(year-2003)]
 add(1,'岛屿数量','个',2022,'01020','D9','1月地图基准')
 for y,c in enumerate('FG',2022):
  for row,title in [(11,'农地'),(12,'森林'),(14,'水面河川水道')]:add(1,title+'面积','万公顷',y,'01070',c+str(row))
 for y,c in enumerate('DE',2024):
  add(14,'消防职员','人',y,'29030',c+'11','4月1日')
 series('06110',16,20,'D/11/官方储备资产/百万美元 H/11/黄金储备估值/百万美元','年末')
 series('11030',14,17,'C/7/光伏发电/太焦 D/7/风力发电/太焦 E/7/地热发电/太焦',fy)
 register('01100')
 for code,a in areas.items():
  n=int(code[-2:])+10
  a.update(station=val('01100','B',n),meanC=val('01100','D',n),rainMM=val('01100','V',n),sunHours=val('01100','R',n))
 extend(S,rows)
 extend_transport(S,rows,train)
 weather(S,areas)
 public_series(S,rows)
 cases(S)
 expand(S,rows)
 latest_facts(S,rows,areas)
 catalogue(S)
 def priority(k):
  if k.startswith(('truckgoods','popvital25')):return 95
  if k=='mfg25-3.xlsx':return 99
  if k=='mfg24-1.xlsx':return 70
  if k=='mofa':return 90
  if k=='train':return 85
  if k.startswith('train2'):return int(k[5:9])-1944
  if k=='foodself.xls':return 78
  if k in ['truck','truckkm','train']:return 77
  if len(k)==7 and k[:2].isdigit():return int(k[:2])
  if re.match(r'y7[345]',k):return int(k[1:3])
  return 76
 rows.sort(key=lambda r:(r[0],r[1],r[3],priority(r[6])))
 latest={(r[1],r[3]):r for r in rows}
 for r in rows:r.append(int(latest[r[1],r[3]]==r))
 def export(name,cols,values):
  with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
   w=csv.writer(f);w.writerow(cols);w.writerows(values)
 def save(name,data):(out/name).write_text(dump(data),encoding='utf8')
 dbfile=out/'atlas.sqlite'
 tmp=out/'japan.tmp'
 shutil.copyfile(dbfile,tmp)
 db=sqlite3.connect(tmp)
 db.executescript("""
 DROP VIEW IF EXISTS jp_current;
 DROP TABLE IF EXISTS jp_value;
 DROP TABLE IF EXISTS jp_pref;
 DROP TABLE IF EXISTS jp_source;
 DROP TABLE IF EXISTS alias;
 DROP TABLE IF EXISTS metadata;
 CREATE TABLE jp_source(id TEXT PRIMARY KEY,url,fetched,sha256,org,title,license);
 CREATE TABLE jp_value(domain INTEGER,name,unit,year INTEGER,period,value NUMERIC,source REFERENCES jp_source(id),locator,kind,preferred INTEGER,PRIMARY KEY(name,year,source));
 CREATE UNIQUE INDEX current_value ON jp_value(name,year) WHERE preferred=1;
 CREATE VIEW jp_current AS SELECT * FROM jp_value WHERE preferred=1;
 CREATE TABLE jp_pref(code TEXT PRIMARY KEY,zh,ja,en,population2025,over65pct2025,area2026,cropsHa2024,affected2024,station,meanC,rainMM,sunHours,geometry);
 CREATE TABLE alias(entity,scheme,alias,PRIMARY KEY(entity,scheme,alias));
 CREATE TABLE metadata(metric PRIMARY KEY,definition,provider,terms,url,sha256);
 """)
 for k,v in S.items():db.execute('insert into jp_source values(?,?,?,?,?,?,?)',[k]+[v[c] for c in ['url','time','sha256','org','title','license']])
 db.executemany('insert into jp_value values(?,?,?,?,?,?,?,?,?,?)',rows)
 for f in fs:db.execute('insert into jp_pref values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',[*f['properties'].values(),dump(f['geometry'])])
 for code,zh,en,local in db.execute('select id,zh,en,local from entity'):
  for scheme,v in [('研究代码',code),('zh',zh),('en',en),('原名或英文回退',local)]:
   if v:db.execute('insert into alias values(?,?,?)',(code,scheme,v))
 for a in json.loads((WORKSPACE_ROOT / 'evidence/countries').read_bytes())[1]:
  if db.execute('select 1 from entity where id=?',(a['id'],)).fetchone():
   for k in ['iso2Code','name']:db.execute('insert or ignore into alias values(?,?,?)',(a['id'],'WB.'+k,a[k]))
 for i in ['日本国','にほん','にっぽん','Nihon','Nippon']:db.execute("insert into alias values('JPN','别名',?)",(i,))
 extras=names({r[0]:list(r[1:]) for r in db.execute('select * from entity')},{})
 db.executemany('insert or ignore into alias values(?,?,?)',extras)
 for c,props in db.execute("select entity,properties from feature where layer='world'"):
  db.execute('insert or ignore into alias values(?,?,?)',(c,'Natural Earth',json.loads(props)['unit']))
 (out/'aliases.js').write_text('const atlasAliases='+dump(list(db.execute('select entity,alias from alias order by entity,scheme')))+';',encoding='utf8')
 for table in ['metadata','alias','jp_source']:
  cur=db.execute('select * from '+table);export(table+'.csv',[c[0] for c in cur.description],cur)
 export('jp_values.csv','领域 指标 单位 年份 周期 数值 来源 定位 类型 首选 网址'.split(),[r+[S[r[6]]['url']] for r in rows])
 export('jp_pref.csv',next(iter(areas.values())).keys(),[a.values() for a in areas.values()])
 geo=dict(type='FeatureCollection',features=fs)
 save('jp_pref.geojson',geo)
 save('jp_sources.json',S)
 (out/'japan-data.js').write_text('const JP='+dump(dict(rows=rows,sources=S,geo=geo))+';',encoding='utf8')
 assert not db.execute('pragma foreign_key_check').fetchall()
 db.commit()
 db.close()
 tmp.replace(dbfile)
 print(len(rows),len(latest),len(S),len(set(r[1] for r in rows)))

if __name__ == '__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--output',type=Path,default=WORKSPACE_ROOT/'atlas')
 build(parser.parse_args().output)
