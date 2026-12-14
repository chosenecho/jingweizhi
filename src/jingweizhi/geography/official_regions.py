"""National tables are kept parallel to the grid models. Each row has a published unit."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from pathlib import Path
from src.jingweizhi.sources.acquire import ROOT,soup
import sys,json,re,math
sys.path.insert(0,str(WORKSPACE_ROOT/'.deps'))
import openpyxl,xlrd
def region(entity,code,name,year,period,n,source,location,method,uids,remarks,ancillary=None):
 assert n>0 and uids and all(uids)
 return dict(entity=entity,code=code,name=name,year=year,as_of=period,population=n,source=source,locator=location,scope=method,members=uids,note=remarks,extra=ancillary or {})
def american(rows):
 for uid,k,label,y,n,b,d,ext,local,mig,res,line in rows:
  yield region('PRI' if k=='72' else 'USA',k,label,y,f'{y}-07-01',n,'us-resident-2025.csv',f'NST-EST2025-ALLDATA • row {line} / POPESTIMATE{y}','常住人口估计',[uid],'Vintage 2025。50 州和哥伦比亚特区纳入美国合计。波多黎各单列。')
def israel(lookup):
 codes={'Jerusalem':'JM','Northern':'Z','Haifa':'HA','Central':'M','Tel Aviv':'TA','Southern':'D'}
 for y in range(2020,2026):
  n=y-1999;k=f'il-pop{n}.xls' if n in [21,22] else f'il-pop{n}.xlsx' if n in (23,24) else f'isr-cbspop{n}.xlsx'
  if k.endswith('.xls'):
   s=xlrd.open_workbook(str(ROOT/k)).sheet_by_index(0);rows=[s.row_values(j) for j in range(s.nrows)];tab=s.name
  else:
   w=openpyxl.load_workbook(ROOT/k,data_only=True);s=w.active;rows=list(s.values);tab=s.title;w.close()
  assert 'LOCALITIES' in rows[0][0] and 'DISTRICT' in rows[1][0] and str(y) in str(rows[5][1]) and '31.12' in rows[4][1],k
  assert abs(rows[8][1]-sum(rows[j-1][1] for j in [10,11,17,20,25,26,29]))<.41,k
  for j in [10,11,17,20,25,26]:
   r=rows[j-1];district=r[0].split(' District')[0];code='IL-'+codes[district]
   comments='以色列统计局年表，单位千人，换算为人。六个区按原名连接，统计覆盖与地图多边形有差异。全国另有独立统计区，未将其计入这六个区。'
   if y<=2022:comments+='该年采用原版年末估计。'
   else:comments+='2022 年普查基准纳入外籍人口，2023 年开始使用新口径，不直接跨断点算增长。'
   if y==2023:comments+='2023 年为初值。'
   yield region('ISR',code,r[0],y,f'{y}-12-31',round(r[1]*1000),k,f'{tab}!B{j}','年末人口估计',[lookup[code]],comments)
def korea(lookup):
 cross={'36':'50','50':'49','51':'42','52':'45'}
 title={'11':'首尔','12':'全南光州统合特别市','26':'釜山','27':'大邱','28':'仁川','29':'光州','30':'大田','31':'蔚山','36':'世宗','41':'京畿道','42':'江原道','51':'江原特别自治道','43':'忠清北道','44':'忠清南道','45':'全罗北道','52':'全北特别自治道','46':'全罗南道','47':'庆尚北道','48':'庆尚南道','50':'济州特别自治道'}
 for y in range(2020,2027):
  m=11 if y==2026 else 12
  key=f'kr-age-dec-{y%100}' if m==12 else 'kr-age-nov-26'
  rows=[list(r.stripped_strings) for r in soup(key).select('table')[-1].select('tr')]
  assert str(y)+'년 '+str(m)+'월' in rows[0] and rows[3][1]=='전국',key
  totals=[int(v.replace(',','')) for v in rows[3][2:15]]
  assert len(rows)==(20 if y==2026 else 21)
  for j in range(13):
   assert totals[j]==sum(int(r[j+2].replace(',','')) for r in rows[4:]),(key,j)
  for r in rows[4:]:
   k=r[0][:2];n=int(r[2].replace(',',''));age=[int(s.replace(',','')) for s in r[4:15]]
   assert sum(age)==n
   members=[lookup['KR-'+j] for j in (['29','46'] if k=='12' else [cross.get(k,k)])]
   remarks='行政安全部月末居民登记，含居住不明登记和登记的在外国民，不含外籍居民。登记代码与制图代码分别保留。'
   if k=='12':remarks+='2026 年该行合并列示两地。地图仍为两区，禁止重复相加。'
   yield region('KOR',k,title[k]+' · '+r[1],y,f'{y}-{m:02}-'+('31' if m==12 else '30'),n,key,'행정기관코드 '+r[0]+' / 총 인구수','居民登记人口',members,remarks,dict(age_0_19=sum(age[:2]),age_20_59=sum(age[2:6]),age_60_plus=sum(age[6:])))
def japan(db,lookup):
 from src.jingweizhi.geography.regions import data
 sums={p:n for p,n in db.execute('select pref,sum(pop2020) from jp_municipal group by pref')}
 seen=set()
 for j,r in data('pop25.xlsx',16):
  if r[0]!='a' or str(r[5]).startswith('00'):continue
  code='JP-'+r[5][:2];assert sums[code]==r[10]
  yield region('JPN',code,r[4].split('_',1)[-1],2020,'2020-10-01',int(r[10]),'pop25.xlsx',f'表 1 · K{j}','国势调查',[lookup[code]],'2025 年普查表中的 2020 年对照总数。')
  seen.add(code)
 assert len(seen)==47
 for k,zh,n in db.execute('select code,zh,population2025 from jp_pref order by code'):
  yield region('JPN',k,zh,2025,'2025-10-01',n,'jp/final','PDF 35 · '+zh,'国势调查',[lookup[k]],'按原表都道府县汇总。市区町村请查日本地图。')
def all_official(db,items,us):
 lookup={s['source_code']:s['uid'] for s in items if s['entity'] in ['KOR','ISR','JPN']}
 records=[*american(us),*israel(lookup),*korea(lookup),*japan(db,lookup),*philippines()]
 assert len({(r['entity'],r['code'],r['year']) for r in records})==len(records)
 assert len([(r['entity'],r['year'],s) for r in records for s in r['members']])==len({(r['entity'],r['year'],s) for r in records for s in r['members']})
 return records

def philippines():
 # 2024 POPCEN. Release 2025-258. Manual review of the regional figure.
 from collections import defaultdict
 groups=defaultdict(list)
 for f in json.loads((WORKSPACE_ROOT / 'evidence/jp/pref').read_bytes())['features']:
  a=f['properties']
  if a['adm0_a3']!='PHL':continue
  code=a['region_cod'][3:]
  if a['name'] in ('Bacolod','Negros Occidental','Siquijor','Negros Oriental'):code='NIR'
  groups[code].append(a['adm1_code'])
 vals={'00':('首都区',14001751),'15':('科迪勒拉',1808985),'01':('伊罗戈',5342453),'02':('卡加延河谷',3777608),'03':('中吕宋',12989074),'40':('卡拉巴松',16933234),'41':('民马罗巴',3245446),'05':('比科尔',6064426),'06':('西米沙鄢',4861911),'07':('中米沙鄢',6640875),'08':('东米沙鄢',4625929),'NIR':('内格罗斯岛区',4904944),'09':('三宝颜半岛',3943837),'10':('北棉兰老',5178326),'11':('达沃',5389422),'12':('南哥打巴托等地',4462776),'13':('卡拉加',2865196),'14':('邦萨摩洛自治区',5691583)}
 assert set(groups)==set(vals) and sum(v for name,v in vals.values())+1708==112729484
 for k,(name,n) in vals.items():
  yield region('PHL',k,name,2024,'2024-07-01',n,'phl-popcen','2025-258 · regional population figure','人口普查',groups[k],'按 2025 年 7 月 17 日公布的普查分区。苏禄沿用当时报表，未按后续行政调整回算。分区边界由旧版制图单元组合，仅作示意。全国另含驻外机构人员 1,708 人。')
