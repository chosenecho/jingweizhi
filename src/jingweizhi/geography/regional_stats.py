"""Transform official regional indicator workbooks and annual civilian activity statistics."""
from src.jingweizhi.geography.regions import ROOT,OUT,dump,writecsv,numeric,jsonfile
import xlrd,openpyxl,re,csv,collections,sqlite3
from openpyxl.utils import get_column_letter as col
from pathlib import Path
import warnings
warnings.filterwarnings("ignore",message="Unknown type for SavedVersions")
groups='人口家庭 自然环境 经济产业 公共财政 教育 就业 文化体育 居住 医疗卫生 福利社保 公共安全 家庭收支'.split()
city_labels=[
'总人口 日本籍人口 外籍人口 住民基本台账人口 0至14岁 15至64岁 65岁以上 人口集中地区人口 出生 死亡 迁入 迁出 昼间人口 家庭总数 普通家庭 核心家庭 单人家庭 有老年成员的核心家庭 年长夫妻家庭 独居老人 结婚 离婚',
'总面积 可居住面积',
'应税收入 缴税人数 民营机构 民营从业者 耕地面积 制造业出货额 制造业雇员 商业年度销售额 批发零售机构 批发零售雇员',
'财政实力指数 实际收支比率 实际公债费比率 收入决算 支出决算 地方税',
'幼儿园 幼儿园在园人数 小学 小学教师 小学生 初中 初中教师 初中生 高中 高中生',
'劳动力 就业 失业 第一产业就业 第二产业就业 第三产业就业 受雇人员 高管 有雇员的业主 无雇员的业主 家庭从业者 当地工作人口 跨区通勤流出 工作地就业人口 跨区通勤流入',
'社区会馆 图书馆',
'有人居住的住宅 自有住宅 租赁住宅 户均住宅建筑面积 非水冲厕所使用人口 垃圾计划收集覆盖人口 垃圾排放总量 垃圾回收率 零售店 餐饮店 大型零售店 百货及综合超市',
'普通医院 普通诊所 牙科诊所 医生 牙医 药剂师',
'老人护理福利设施 儿童福利设施 保育所 国民健康保险参保人员']
def clean(a):return str(a).strip().replace('\n','').replace('\r','')
def district():
 cities={x['code']:x for x in csv.DictReader((OUT/'jp_municipal.csv').open(encoding='utf-8-sig'))}
 levels={}
 catalog=[];detail=[]
 for level in ['city','pref']:
  keys=sorted(cities) if level=='city' else [f'{i:02}' for i in range(1,48)]
  records={k:[] for k in keys};metrics=[];names={}
  for i in range(1,11 if level=='city' else 13):
   fn=f'{level}{i}.xlsx'
   ws=xlrd.open_workbook(file_contents=(ROOT/fn).read_bytes()).sheet_by_index(0)
   city=level=='city'
   cols=[j for j in range(10,ws.ncols) if str(ws.cell_value(7 if city else 8,j)).strip() and (city or j%2)]
   pos={}
   for n in range(10 if city else 13,ws.nrows):
    code=clean(ws.cell_value(n,1 if city else 7))
    if code in records:
     assert code not in pos,(fn,code)
     pos[code]=n;names[code]=clean(ws.cell_value(n,9))
   if set(pos)!=set(keys):print('missing',fn,len(set(keys)-set(pos)))
   if city:assert len(city_labels[i-1].split())==len(cols),(fn,len(cols))
   for ix,j in enumerate(cols):
    def header(n):return clean(ws.cell_value(n,j))
    ja=header(5 if city else 6);en=header(6 if city else 7)
    unit=header(8 if city else 9).split(':')[0]
    year=header(9 if city else 10).removesuffix('.0')
    mid=header(7 if city else 8)
    m=dict(code=mid,name=city_labels[i-1].split()[ix] if city else ja,ja=ja,en=en,year=year,unit=unit,group=groups[i-1],source=fn,column=col(j+1),level=level)
    assert mid and ja and en and year,(fn,j,m)
    for code in keys:
     n=pos.get(code)
     raw=ws.cell_value(n,j) if n is not None else ''
     val=numeric(raw)
     if val is not None and int(val)==val:val=int(val)
     records[code].append(val)
     detail.append(dict(level=level,id=code,indicator=mid,year=year,value=val,flag='' if val!=None else str(raw).strip() or '未收录',source=fn,cell=col(j+1)+str(n+1) if n is not None else ''))
    m['available']=sum(v[-1]!=None for v in records.values())
    metrics.append(m);catalog.append(m)
  assert len(set(m['code'] for m in metrics))==len(metrics)
  levels[level]={'keys':keys,'metrics':metrics,'records':records,'english':names}
  print(level,len(names),len(metrics),sum(m['available'] for m in metrics))
 writecsv(OUT/'jp_regional_dictionary.csv',catalog)
 writecsv(OUT/'jp_regional_values.csv',detail)
 (OUT/'regional-data.js').write_text('const REGION='+dump(levels)+';',encoding='utf8')
 return detail
def commercial():
 airports=[];ports=[];summary=[]
 sheet=openpyxl.load_workbook(ROOT/'airports.xlsx',read_only=True,data_only=True).worksheets[1]
 rows=list(sheet.values)
 for n,row in enumerate(rows):
  if '空港名' not in str(row[1]):continue
  label=re.sub(r'\s+','',str(row[2]))
  if not any(label.endswith('（'+category+'）') for category in ['会社管理','国管理','地方管理','特定地方管理']):continue
  for year in range(2021,2026):
   i=n+year-2011
   r=rows[i];g=rows[i+29]
   if str(r[1]).strip() not in ('','None',str(year-2018)) or g[1]!=r[1]:raise ValueError((n,i,year,g[1],r[1]))
   if not any(type(v) in (float,int) for v in (r[12],g[8],r[4])):continue
   airports.append(dict(name=label.split('（')[0],year=year,passengers=numeric(r[12]),domestic=numeric(r[11]),international=numeric(r[8]),cargo_t=numeric(g[8]),landings=numeric(r[4]),category=label.split('（')[1][:-1],source='airports.xlsx',locator=f'表2 M{i+1} / I{i+30}'))
 for y in range(2020,2025):
  allsum=[]
  for j in (0,1,2):
   file=f'p{y}-{j}.xlsx'
   ws=openpyxl.load_workbook(ROOT/file,read_only=True,data_only=True).worksheets[-1]
   grid=list(ws.values);total=grid[4][2 if j==0 else 5]
   allsum.append(total)
   if j==0:continue
   sub=0;pref=''
   for i,r in enumerate(grid[3:],4):
    if r[0]:pref=re.sub(r'\s','',str(r[0]))
    if not r[2]:continue
    name=re.sub(r'\s','',str(r[2]))
    vals=[numeric(a) for a in r[5:10]]
    if vals[0] is None:continue
    sub+=vals[0]
    ports.append(dict(pref=pref,name=name,year=y,tonnes=vals[0],export_t=vals[1],import_t=vals[2],domestic_out=vals[3],domestic_in=vals[4],source=file,locator=ws.title+f'!F{i}'))
   assert sub==total,(y,j,sub,total)
  assert sum(allsum[1:])==allsum[0]
  summary.append(dict(year=y,port_total=allsum[0],ports=sum(p['year']==y for p in ports)))
 assert len({(r['name'],r['year']) for r in airports})==len(airports)
 print('commercial',len(airports),len(ports),summary)
 writecsv(OUT/'jp_airports.csv',airports);writecsv(OUT/'jp_ports.csv',ports)
 (OUT/'commercial.js').write_text('const COMMERCIAL='+dump(dict(airports=airports,ports=ports,summary=summary))+';',encoding='utf8')
if __name__=='__main__':
 commercial()
 district()

