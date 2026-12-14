"""Japan monthly public transport and economic series. No extrapolation between vintages."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import sys
sys.path.insert(0,str(WORKSPACE_ROOT/'.deps'))
import csv,json,sqlite3,re,math,unicodedata
from collections import Counter,defaultdict
from datetime import datetime
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter as col
from src.jingweizhi.sources.acquire import ROOT,soup,estat,digest
OUT=(WORKSPACE_ROOT / 'atlas')
# Metric codes stay constant across all editions. Each observation is traceable to its own cell.
metrics={}
sources={}
rows={}
requirements=set()
group=['铁路运输','公路运输','航空运输','国内航运']
agency=['鉄道輸送統計速報','自動車輸送統計速報','航空輸送統計速報','内航船舶輸送統計速報']
def norm(x):return unicodedata.normalize('NFKC',str(x or '')).strip()
def serial(s):
 y,m=map(int,s.split('-'));assert 1<=m<=12,s
 return y*12+m
def receipt(k,title,pub,link,listing=None):
 f=ROOT/k
 m=json.loads((ROOT/(k+'.meta')).read_bytes())
 assert digest(f)==m['sha256']
 requirements.add(k)
 if listing:requirements.add(listing)
 sources[k]=(title,pub,m['url'],link,m['sha256'],m.get('retrieved',''),listing)
 if f.read_bytes()[:2]==b'PK':return load_workbook(f,data_only=True)
 import xlrd
 from openpyxl import Workbook
 # Several e-Stat fileKind=0 responses are legacy XLS regardless of the cache key.
 raw=xlrd.open_workbook(f);sheet=raw.sheet_by_name('用途別_月次')
 w=Workbook();s=w.active;s.title=sheet.name
 for r in range(sheet.nrows):
  s.append([int(v) if type(v)==float and int(v)==v else v for v in sheet.row_values(r)])
 raw.release_resources()
 return w
def emit(code,cat,name,unit,note,ym,s,cell,src,kind,yoy=None,mode=None,scale=1):
 val=s[cell].value
 if isinstance(val,str) and re.fullmatch(r'-?\d+(\.\d+)?',norm(val)):val=float(norm(val))
 assert type(val) in (int,float) and math.isfinite(val),(s.title,src,cell,val)
 assert '2021-01'<=ym<='2026-12',ym
 meta=(cat,name,unit,note)
 if code in metrics:assert metrics[code]==meta,(metrics[code],meta)
 else:metrics[code]=meta
 k=(code,ym,src)
 assert k not in rows,k
 rows[k]=(val*scale,kind,s.title,cell,yoy,mode,scale)
def enumerate_bulletins():
 for j in range(4):
  observed=set()
  for p in [1,2]:
   listing=f'monthly-e-{j}-{p}'
   link=json.loads((ROOT/(listing+'.meta')).read_bytes())['url']
   for a in soup(listing).select('a[href*=file-download][href*="fileKind=0"]'):
    text=' '.join(a.parent.parent.parent.stripped_strings)
    y,m,d=re.search(r'調査年月 (\d+)年(\d+)月 公開（更新）日 (\d+-\d+-\d+)',text).groups()
    if int(y)<2021:continue
    ym=f'{y}-{int(m):02}'
    assert ym not in observed,(ym,j)
    observed.add(ym)
    ident=re.search('statInfId=([0-9]+)',a['href'])[1]
    src=f'transport-{j}-{ident}.xlsx'
    w=receipt(src,agency[j]+' · '+ym,d,link,listing)
    assert sources[src][2]==estat(ident)
    bulletin(j,w,src,ym)
    w.close()
  assert {serial(q) for q in observed}==set(range(serial('2021-01'),serial('2026-09')+1))
def bulletin(j,w,src,ym):
 def field(t,key,name,unit,cell,info,change=None):
  s=w.worksheets[t]
  if norm(s[cell].value) in ('-','***','…','...','―'):return
  ch=s[change].value if change else None
  delta=round(ch-100,6) if isinstance(ch,(int,float)) and ch>0 else None
  emit('e'+str(j)+'_'+key,group[j],name,unit,info,ym,s,cell,src,'快报',delta,'%' if delta is not None else None)
 if j==0:
  for t,names in enumerate([['全行业','JR','非 JR'],['全行业','集装箱','整车']]):
   kind='旅客' if not t else '货物'
   s=w.worksheets[t]
   assert s['A5'].value=='合計' and s['B4'].value==['千人','トン'][t]
   extra=norm(s['D4'].value)=='%'
   assert norm(s['E4' if extra else 'D4'].value)==['千人キロ','千トンキロ'][t]
   comparison=[c.column_letter for c in s[3] if '前年同月比' in norm(c.value)]
   assert len(comparison)==2 and comparison[0] in ['C','D'] and comparison[1] in ['E','F','G']
   for i,part in enumerate(names):
    for z,(u,a,b) in enumerate(zip([('千人次','千人公里'),('吨','千吨公里')][t],'BE' if extra else 'BD',comparison)):
     field(t,f'{t}{i}{z}',part+' · 铁路'+kind+('周转量' if z else '运输量'),u,a+str(i+5),('旅客含轨道交通，非 JR 按日方民铁口径。' if not t else '铁路货运合计包括集装箱和整车。')+'分项存在取整误差。',b+str(i+5))
 elif j==1:
  for t,groups in enumerate([{'C':'货车合计','D':'营业用','E':'营业普通货车','K':'营业小型货车','L':'营业特殊用途车','M':'营业轻型货车','N':'自用货车'},{'C':'营业客运合计','D':'巴士','E':'公共巴士','F':'普通公共巴士','G':'高速公共巴士','H':'包车','I':'营业乘用车'}]):
   s=w.worksheets[t]
   assert norm(s['A8'].value)==['輸送トン数','輸送人員'][t],(src,s['A8'].value)
   moved=next(i for i in (10,11) if s['A'+str(i)].value==['輸送トンキロ','輸送人キロ'][t])
   assert s['B'+str(moved)].value==['千トンキロ','千人キロ'][t]
   assert '前年同月比' in s['A'+str(moved+1)].value
   for a,part in groups.items():
    for z,(u,n) in enumerate(zip([('千吨','千吨公里'),('千人次','千人公里')][t],[8,moved])):
     field(t,f'{t}{a}{z}',part+' · '+['货物','旅客'][t]+('周转量' if z else '运输量'),u,a+str(n),('自用货车和营业货车分列。' if not t else '旅客限营业用。客车按原表座位数与业务类型分类。')+'合计与其分项请勿相加。'+('月报原值按百万单位取整后换算，尾数精度与快报不同。' if z else ''),a+str(n+1))
 elif j==2:
  s=w.worksheets[0]
  assert norm(s['B7'].value)=='輸送人数' and norm(s['B11'].value)=='貨物輸送重量',(src,s['B7'].value,s['B11'].value)
  for a,part in zip('DEFH',['国内定期','国内干线','国内地方线','国际']):
   for n,name,u in [(4,'飞行班次','次'),(7,'旅客量','人次'),(8,'旅客周转量','千人公里'),(9,'座位公里','千座公里'),(10,'客座率','%'),(11,'货物运输量','千克'),(13,'邮件运输量','千克'),(16,'货物周转量','千吨公里')]:
    assert norm(s['C'+str(n)].value)=={4:'回',7:'人',8:'千人キロ',9:'千座席キロ',10:'%',11:'kg',13:'kg',16:'千トンキロ'}[n]
    field(0,a+str(n),part+' · '+name,u,a+str(n),'日本公司口径。国内定期含干线与地方线，另列的其他航班未加进定期。国际线含第三国间运输。货物重量不含邮件和超额行李。')
 elif j==3:
  s=w.worksheets[0]
  assert norm(s['B7'].value)=='合計' and norm(s['B11'].value)=='貨物船',(src,s['B7'].value,s['B11'].value)
  for n,name in [(7,'内航合计'),(11,'货船'),(12,'油船'),(13,'推驳船及驳船')]:
   for z,(u,a,b) in enumerate(zip(['千吨','千吨公里'],'EG','FH')):
    field(0,str(n)+a,name+' · '+('周转量' if z else '运输量'),u,a+str(n),'日本国内营业性海运。合计、货船、油船和驳船分别列示，取整后可能有尾差。',b+str(n))

# The ministry's economic digest reports varying end dates, subsets, and old releases.
# Read the month column separately from the year. Some sheets repeat a base date in the year column.
P='千人次'
V='百万日元'
A='千平方米'
digest_tables={
 '1_passenger':('旅客与旅行',[
  (0,['公共巴士旅客','出租车旅客','出租车实载率'],[P,P,'%'],'营业巴士限 11 座及以上的乘合巴士。出租车按 10 座及以下的营业乘用车统计。'),
  (1,['JR 旅客','JR 定期票旅客','JR 非定期票旅客','新干线旅客'],[P]*4,'新干线是其中一个分项。未公布分项的快报月份只显示总量。'),
  (2,['非 JR 铁道旅客','非 JR 定期票旅客','非 JR 非定期票旅客'],[P]*3,'民铁含 JR 以外的全部铁路及轨道运营商。'),
  (3,['长途轮渡旅客','长途轮渡运送汽车'],['人次','辆次'],'日本国土交通省调查的长途轮渡，不含全部内航客船。'),
  (4,['国内航空旅客','国内干线航空旅客','国内地方线航空旅客','国际航空旅客'],[P]*4,'月例表中的快报仅覆盖部分航司，2026 年 11 月刊国内线为 10 家主要公司，国际线为日航和全日空。快报同比按快报样本比较。完整调查见航空运输。')]),
 '2_cargo':('货运与贸易',[
  (0,['营业货车运输量','营业普通货车运输量'],['千吨']*2,'营业用货车总计含普通、小型、特殊用途及轻型车，不含自用货车。'),
  (1,['铁路货运总量','整车货运量','铁路集装箱货运量'],['吨']*3,'铁路运输统计月报及快报。分项分别取整，分项之和与总量可能有差异。'),
  (2,['内航货船运输量','内航油船运输量','外贸出口集装箱','外贸进口集装箱'],['千吨','千吨','万 TEU','万 TEU'],'内航不含自用船舶。外贸集装箱快报来自港口运输企业申报，快报同比使用同类快报。TEU 为二十英尺标准箱。'),
  (3,['海运出口额','海运进口额'],[V,V],'海运金额由贸易统计总额扣除航空货物金额得到。'),
  (4,['国内航空货运量','国际航空货运量'],['吨']*2,'月例表快报仅覆盖部分航司，2026 年 11 月刊国内线为日航及全日空，国际线另含日本货物航空。国际线含第三国间运输。完整调查另见航空运输，单位不同。'),
  (5,['空运出口额','空运进口额'],[V,V],'日本财务省贸易统计，金额与运输重量属不同统计。')]),
 '3_tourism':('旅客与旅行',[
  (0,['入境外国访客','日本人出境'],['人次','人次'],'日本政府观光局入境及出境统计。多次出行按人次计。'),
  (2,['住宿总人夜','外国人住宿人夜','外国人住宿占比'],['万人夜','万人夜','%'],'住宿旅行统计调查，儿童和婴幼儿包含在总人数中。')]),
 '4_other':('仓储、车辆与造船',[
  (0,['普通仓库入库量','普通仓库保管余额','普通仓库周转率'],['千吨','千吨','%'],'营业普通仓库样本，2026 年 11 月刊覆盖 21 家经营者。周转率为进出库量之和除以上月末及本月末余额之和。'),
  (2,['汽车保有量'],['辆'],'月末登记汽车、小型二轮和轻型汽车合计。'),
  (3,['高速公路通行量','其中大型车通行量'],['万车次']*2,'东、中、西日本高速公路三家运营商合计，重复行驶按次计。'),
  (4,['新造铁路车辆','新造铁路车辆产值'],['辆','千日元'],'铁路车辆生产动态统计月报，统计新造车辆。'),
  (5,['竣工船舶','竣工船舶总吨','竣工船价'],['艘','总吨 GT','千日元'],'造船统计快报。总吨是容积计量指标，与载重吨口径不同。')]),
 '1_jyuchu':('建设与住房',[
  (0,['建设总承包订单'],[V],'以建设工程订单统计为准。订单金额不能直接用于推算竣工产值。'),
  (1,['公共机构订单','民间等订单'],[V]*2,'按发包主体分类的总承包订单。'),
  (2,['土木工程订单','建筑及设备订单','机械装置等工程订单'],[V]*3,'按工程类别划分的总承包订单。'),
  (4,['建设分包订单'],[V],'包含分包合同，不能同总承包合同简单相加。')]),
 '2_jyucha':('建设与住房',[
  (0,['新建住房开工套数'],['套'],'住宅开工统计，以开工月记录。'),
  (1,['自住住房开工套数','出租住房开工套数','单位住房开工套数','出售住房开工套数'],['套']*4,'日本住宅开工统计，按预定使用关系划分。')]),
 '3_kencha':('建设与住房',[
  (1,['民间非住宅建筑开工面积'],[A],'建筑开工统计，民间非居住建筑的开工楼面面积。'),
  (2,['办公建筑开工面积','商店开工面积','工厂开工面积','仓库开工面积'],[A]*4,'民间非居住建筑按主要用途选列，分项合计不等于全部。')])
}
def read_digest():
 for edition,pub in [('611','2024-11'),('711','2025-11'),('811','2026-11-30')]:
  for k,(cat,sets) in digest_tables.items():
   construction=k.endswith(('jyuchu','jyucha','kencha'))
   if construction and edition=='611':continue
   src=('monthly-'+k[2:] if edition=='811' and not construction else f'mlit-{edition}-{k}')+'.xlsx'
   url='https://www.mlit.go.jp/statistics/details/geturei_.html'
   w=receipt(src,'国土交通月例経済 · '+pub[:7]+' · '+k.split('_')[1],pub,url)
   for j,names,units,note in sets:
    s=w.worksheets[j]
    assert s.title.strip().startswith(chr(9312+(1 if k=='3_tourism' and j==2 else j))),s.title
    urow=next(r for r in range(1,9) if any(norm(c.value)=='前年同月比' for c in s[r]))
    start=next(c.column for c in s[urow] if norm(c.value)=='前年同月比')-1
    last=None
    for r in range(urow+1,urow+38):
     a,b=[s.cell(r,x).value for x in (start-3,start-2)]
     if isinstance(b,datetime):
      ym=f'{a.year:04}-{b.month:02}'
     else:
      ym=f'{int(norm(a).strip("年")):04}-{int(norm(b).strip("月")):02}'
     assert serial(ym)<=serial(pub[:7]) and (not last or serial(ym)==serial(last)+1),(src,s.title,r,a,b,last,ym)
     last=ym
     for n,(item,unit) in enumerate(zip(names,units,strict=True)):
      z=start+n*4
      flag=norm(s.cell(r,z-1).value).lower()
      value=s.cell(r,z).value
      if type(value) not in (int,float):
       assert norm(value) in ('','-','…','―','...','***','×','*'),(s.title,r,z,value)
       continue
      assert flag in ('p','r',''),(src,s.title,r,z,flag)
      comp=s.cell(r,z+2).value if z+2<=s.max_column else None
      yoy=comp if type(comp) in (int,float) else None
      mode=None if yoy is None else ('百分点' if unit=='%' else '%')
      emit(f'd_{k}_{j}_{n}',cat,item,unit,note,ym,s,col(z)+str(r),src,{'p':'快报','r':'修订','':'未标记'}[flag],yoy,mode)
   w.close()

def insert_sea_pdf(issued,link,listing):
 import pymupdf
 k='mlit-202311-sea.pdf'
 f=ROOT/k
 m=json.loads((ROOT/(k+'.meta')).read_bytes())
 assert digest(f)==m['sha256'] and m['url']==estat('000040146738',2)
 requirements.add(k)
 sources[k]=('内航船舶輸送統計月報 · 2023-11',issued,m['url'],link,m['sha256'],m.get('retrieved',''),listing)
 with pymupdf.open(f) as doc:
  lines=norm(doc[7].get_text(sort=True)).splitlines()
 assert '令和5年11月' in lines[0]
 for key,n,amount,moved in [('合計',7,25664,13052798),('貨物船',11,16080,8448217),('油送船',12,8323,4353550),('プッシャーバージ・台船',13,1262,251031)]:
  line=next(q for q in lines if ''.join(q.split()).startswith(key))
  parts=re.findall(r'[0-9,]+(?:\.[0-9]+)?',line)
  assert len(parts)==4 and int(parts[0].replace(',',''))==amount and int(parts[2].replace(',',''))==moved
  for a,i,value in [('E',1,amount),('G',3,moved)]:
   code=f'e3_{n}{a}'
   rows[code,'2023-11',k]=(value,'月报','PDF 第 8 页',key+' / '+('千トン' if a=='E' else '千トンキロ'),round(float(parts[i])-100,5),'%',1)
def monthly_releases():
 # Most recent comparable window in the annual December tables plus the latest 2026 volume.
 # The rail index beside monthly totals is based on a fiscal-year average, not year-on-year.
 for j in (4,5,6):
  for year in range(2021,2027):
   key=f'trans-ref-{j}-{year}'+('-m' if j==6 else '')
   link=json.loads((ROOT/(key+'.meta')).read_bytes())['url']
   selected=0
   for a in soup(key).select('a[href*=file-download][href*="fileKind=0"]'):
    text=' '.join(a.parent.parent.parent.stripped_strings)
    y,m,d=re.search(r'調査年月 (\d+)年(\d+)月 公開（更新）日 (\d+-\d+-\d+)',text).groups()
    if j<6 and int(m)!=({4:7,5:5}[j] if year==2026 else 12):continue
    selected+=1
    ident=re.search('statInfId=([0-9]+)',a['href'])[1]
    src=f'transport-{j}-{ident}.xlsx'
    issue=f'{y}-{int(m):02}'
    typename=['鉄道輸送統計月報','自動車輸送統計月報','内航船舶輸送統計月報'][j-4]
    w=receipt(src,typename+' · '+issue,d,link,key)
    assert sources[src][2]==estat(ident)
    def revise(code,s,cell,ym,delta=None,scale=1):
     c=s[cell].value
     if norm(c) in ('-','***','―','…'):return
     cat,name,u,note=metrics[code]
     assert ym<=issue and serial(issue)-serial(ym)<=12,(src,ym)
     emit(code,cat,name,u,note,ym,s,cell,src,'月报',delta,None if delta is None else '%',scale)
    if j==4:
     t=0 if '旅客' in text else 1
     for z,s in enumerate(w.worksheets[:2]):
      assert norm(s['D4'].value).startswith(['JR','コンテナ'][t]),(src,t)
      dates=[]
      for r in range(8,31):
       mm=re.fullmatch(r'(\d{4})年(\d{1,2})月',norm(s['A'+str(r)].value))
       if not mm:continue
       ym=f'{mm[1]}-{int(mm[2]):02}';dates.append(ym)
       if ym<'2021-01':continue
       for i,letter in enumerate('BDF'):revise(f'e0_{t}{i}{z}',s,letter+str(r),ym)
      assert dates[-1]==issue and len(dates)>=12,(src,dates)
    elif j==5:
     s=w.worksheets[0]
     t,z=divmod(int(s.title.split('-')[-1])-1,2)
     mapping=dict(zip('CEGSUWY','CDEKLMN')) if t==0 else dict(zip('CEGIKMO','CDEFGHI'))
     assert norm(s['G6'].value)==['普通車','乗合計'][t]
     assert s['C'+str(8-t)].value==[['千トン','百万トンキロ'],['千人','百万人キロ']][t][z]
     dates=[]
     for r in range(10,38):
      mm=re.fullmatch(r'(\d{4})00(0[1-9]|1[012])\2',norm(s['B'+str(r)].value))
      if not mm:continue
      ym=mm[1]+'-'+mm[2];dates.append(ym)
      if ym<'2021-01':continue
      for letter,c in mapping.items():
       dy=s.cell(r,ord(letter)-63).value
       revise(f'e1_{t}{c}{z}',s,letter+str(r),ym,round(dy-100,6) if isinstance(dy,(float,int)) else None,1000 if z else 1)
     if src=='transport-5-000040268885.xlsx':
      # Exclude malformed B36. The 2025-12 issue gives 2024-12 with a valid time code.
      assert norm(s['B36'].value)=='20240011212' and dates[-1]=='2024-11' and len(dates)==12
     else:assert dates[-1]==issue and len(dates)>=12,(src,dates)
    else:
     s=w['用途別_月次']
     if src=='transport-6-000040146738.xlsx':
      # e-Stat lists November, but the worksheet labels and figures are October.
      # Use the independently checked November PDF issued under the same statInfId.
      assert norm(s['B3'].value)=='2023001010' and issue=='2023-11' and s['G7'].value==26327
      w.close();sources.pop(src)
      insert_sea_pdf(d,link,key)
      continue
     assert norm(s['B3'].value)==issue.replace('-','00')+issue[-2:],(src,s['B3'].value)
     hits=set()
     for r in range(7,s.max_row+1):
      if s['C'+str(r)].value!=11 or s['E'+str(r)].value!=11:continue
      n={11:7,12:11,18:12,19:13}[s['A'+str(r)].value]
      for a,b,c in zip('GI','HJ','EG'):
       dy=s[b+str(r)].value
       revise('e3_'+str(n)+c,s,a+str(r),issue,round(dy-100,6) if isinstance(dy,(float,int)) else None)
      hits.add(n)
     assert len(hits)==4,src
    w.close()
   assert selected=={4:2,5:4,6:8 if year==2026 else 12}[j],(j,year,selected)



def build(inputs=False):
 enumerate_bulletins()
 monthly_releases()
 read_digest()
 index=(WORKSPACE_ROOT / 'jp-month-files.txt')
 needed=''.join(k+'\n' for k in sorted(requirements))
 ranks=defaultdict(list)
 for code,ym,src in rows:ranks[code,ym].append(src)
 first={k:max(v,key=lambda h:(rows[k[0],k[1],h][1]=='月报',sources[h][0].split(' · ')[-1] if h.startswith('transport-') else '',sources[h][1])) for k,v in ranks.items()}
 print(len(metrics),'monthly series,',len(rows),'including editions,',len(first),'preferred,',len(sources),'source tables')
 if inputs:
  index.write_text(needed,encoding='utf-8')
  return
 assert index.read_text(encoding='utf-8')==needed
 db=sqlite3.connect(OUT/'atlas.sqlite')
 db.executescript("""
 PRAGMA foreign_keys=ON;
 BEGIN;
 DROP VIEW IF EXISTS jp_month_detail;
 DROP TABLE IF EXISTS jp_month;
 DROP TABLE IF EXISTS jp_month_metric;
 DROP TABLE IF EXISTS jp_month_source;
 CREATE TABLE jp_month_metric(id TEXT PRIMARY KEY,category TEXT NOT NULL,name TEXT NOT NULL,unit TEXT NOT NULL,scope_note TEXT NOT NULL) WITHOUT ROWID;
 CREATE TABLE jp_month_source(id TEXT PRIMARY KEY,title TEXT NOT NULL,issued TEXT NOT NULL,url TEXT NOT NULL,catalog_url TEXT NOT NULL,sha256 TEXT NOT NULL,retrieved TEXT NOT NULL,listing TEXT) WITHOUT ROWID;
 CREATE TABLE jp_month(metric TEXT REFERENCES jp_month_metric(id),month TEXT NOT NULL,source TEXT REFERENCES jp_month_source(id),
 value REAL NOT NULL,status TEXT NOT NULL,sheet TEXT NOT NULL,cell TEXT NOT NULL,reported_change REAL,change_unit TEXT,source_multiplier INTEGER NOT NULL CHECK(source_multiplier IN (1,1000)),
 preferred INTEGER NOT NULL CHECK(preferred IN (0,1)),PRIMARY KEY(metric,month,source)) WITHOUT ROWID;
 CREATE UNIQUE INDEX month_primary ON jp_month(metric,month) WHERE preferred=1;
 CREATE VIEW jp_month_detail AS SELECT m.metric,x.category,x.name,x.unit,m.month,m.value,m.status,m.reported_change,m.change_unit,m.preferred,
 m.source,r.issued,m.sheet,m.cell,r.title,r.url,x.scope_note,m.value/m.source_multiplier AS source_value,m.source_multiplier FROM jp_month m JOIN jp_month_metric x ON x.id=m.metric JOIN jp_month_source r ON r.id=m.source;
 """)
 for table,entries in [('jp_month_metric',metrics),('jp_month_source',sources)]:
  db.executemany('insert into '+table+' values('+','.join(['?']*(1+len(next(iter(entries.values())))))+')',[(k,*v) for k,v in sorted(entries.items())])
 db.executemany('insert into jp_month values(?,?,?,?,?,?,?,?,?,?,?)',[(k,y,s,*v,int(s==first[k,y])) for (k,y,s),v in sorted(rows.items())])
 db.commit()
 for name in ['jp_month_detail','jp_month_metric','jp_month_source']:
  with (OUT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
   refs=db.execute('select * from '+name+(' order by metric,month,issued desc' if name=='jp_month_detail' else ' order by id'))
   w=csv.writer(f);w.writerow([e[0] for e in refs.description]);w.writerows(refs)
 payload=dict(items=[(k,*v) for k,v in metrics.items()],sources=sources,values=defaultdict(list))
 for code,ym,src,v,kind,sheet,cell,dy,dt,scale,primary in db.execute('select * from jp_month order by metric,month,preferred desc,source desc'):
  payload['values'][code].append([ym,v,kind,dy,dt,src,sheet,cell,primary,scale])
 (OUT/'monthly-data.js').write_text('const JP_MONTH='+json.dumps(payload,ensure_ascii=False,allow_nan=False,separators=(',',':'))+';',encoding='utf-8')
 db.close()
if __name__=='__main__':build('--inputs' in sys.argv)
