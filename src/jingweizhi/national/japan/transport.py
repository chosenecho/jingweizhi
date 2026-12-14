"""Cross-year checks against passenger, freight and road statistical publications."""
from src.jingweizhi.national.japan.supplement import *
from pathlib import Path
import io,collections
def extend_transport(S,rows,train):
 def insert(d,title,u,y,v,k,cell,kind='原表',p=FY):
  assert type(v) in (int,float),(d,title,u,y,v,k,cell)
  rows.append([d,title,u,y,p,v,k,cell,kind])
 mlit='日本国土交通省'
 for y in range(2021,2026):
  k=f'train{y}.xlsx'
  if y==2025:k='train'
  else:
   register(S,k,'鉄道輸送統計年報 表1–3 · FY'+str(y),mlit)
   f=xlrd.open_workbook(file_contents=(ROOT/k).read_bytes())
  def val(i,r,c):return train.worksheets[i-1].cell(r,c).value if y==2025 else f.sheet_by_index(i-1).cell_value(r-1,c-1)
  for i,r,name in [(1,5,'铁路'),(1,6,'定期票'),(1,7,'非定期票'),(1,8,'JR集团'),(2,5,'新干线'),(3,5,'铁路'),(3,6,'铁路集装箱'),(3,7,'铁路整车')]:
   for j in (4,7):
    assert int(val(i,4,j))==y
    if y==2025 and r==5 and i in [1,3]:continue
    suffix,u=('客运量','百万人次') if j==4 else ('旅客周转量','百万人公里')
    if i==3:suffix,u=('货运量','千吨') if j==4 else ('货运周转量','百万吨公里')
    if suffix=='客运量' and name.endswith('票'):suffix='旅客量'
    for c in ([j-1,j] if y>=2024 else [j]):
     insert(3,name+suffix,u,y+c-j,round(val(i,r,c),5),k,f'表{i}!{get_column_letter(c)}{r}')
 for k,n,u in [('motorpass.xls','客运量','千人次'),('motorpkm.xls','旅客周转量','百万人公里')]:
  register(S,k,'自動車輸送統計年報 総括表 '+n+' FY2025',mlit)
  s=openpyxl.load_workbook(io.BytesIO((ROOT/k).read_bytes()),data_only=True).active
  for r in range(21,26):
   y=int(s[f'B{r}'].value)//1000000
   assert y==2000+r and s[f'B{r}'].value==y*1000000
   for c,name in [('E','巴士'),('I','普通线路巴士'),('K','高速线路巴士'),('M','包车巴士')]:
    insert(4,name+n,u,y,s[c+str(r)].value,k,c+str(r))
 records=[]
 for ed in range(2021,2026):
  k=f'road{ed}-5.xlsx';s=sheet(k[:-5])
  register(S,k,'道路統計年報 '+str(ed)+' 表4 都道府県別道路現況総括表',mlit)
  grouped=collections.defaultdict(list)
  for i in range(8,81):
   code=normalize(s[f'A{i}'].value)[:2]
   if code.isdigit():grouped[code].append(i)
  assert len(grouped)==47
  for code,ids in sorted(grouped.items()):
   r=dict(code='JP-'+code,year=ed-1)
   for c,label in [('B','gross_km'),('I','actual_km'),('P','improved_km'),('R','paved_ex_simple_km'),('S','sidewalk_km')]:
    r[label]=round(sum(s[f'{c}{i}'].value for i in ids)/1000,3)
   r['source']=k;r['rows']='+'.join(map(str,ids))
   records.append(r)
  for c,label,n in [('B','gross_km','道路总延长'),('I','actual_km','道路实际延长'),('P','improved_km','改良道路延长'),('R','paved_ex_simple_km','铺装道路·不含简易铺装'),('S','sidewalk_km','设有人行道的道路延长')]:
   total=s[c+'81'].value/1000
   assert abs(sum(r[label] for r in records[-47:])-total)<.00001
   if ed>=2022:insert(4,n,'公里',ed-1,total,k,c+'81','米换算公里','3月31日')
 writecsv(OUT/'jp_roads_by_pref.csv',records)
 (OUT/'road-pref.js').write_text('const ROADPREF='+dump(records)+';',encoding='utf8')
 k='road2025-1.xlsx';s=sheet(k[:-5]);register(S,k,'道路統計年報 2025 表1-1 道路現況の推移',mlit)
 for r in range(182,190,2):
  y=2021+(r-182)//2
  assert int(s[f'A{r}'].value)==y-2019
  for col,n in [('B','高速汽车国道通车里程'),('I','一般国道实际里程'),('R','都道府县道实际里程'),('X','市町村道实际里程')]:
   insert(4,n,'公里',y,s[col+str(r)].value/1000,k,col+str(r),'米换算公里','3月31日')
 print('roads by pref',len(records))

