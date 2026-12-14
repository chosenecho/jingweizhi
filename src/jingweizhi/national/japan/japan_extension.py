"""Official retroactive manufacturing series and final food balance tables."""
from src.jingweizhi.geography.regions import OUT,ROOT,writecsv,dump
from src.jingweizhi.national.japan.supplement import register,book,FY
from openpyxl.utils import get_column_letter
import openpyxl,math,csv,json,re
CATEGORIES='制造业合计 食品 饮料烟草饲料 纺织 木材制品 家具装具 纸浆与纸 印刷 化学工业 石油煤炭制品 塑料 橡胶 皮革毛皮 窑业土石 钢铁 有色金属 金属制品 通用机械 生产机械 业务机械 电子元件与电路 电气机械 信息通信设备 运输设备 其他制造'.split()
SECTORS=dict(zip(['0000']+[f'{n:02}00' for n in range(9,33)],CATEGORIES))
def industry(S,rows):
 records=[]
 for k in ('mfg25-3.xlsx','mfg24-1.xlsx','y7309030.xlsx'):
  ref=k=='mfg24-1.xlsx';older=k.startswith('y73')
  if not older:
   title='2025 年経済構造実態調査 · 製造業事業所調査 · 産業別 第１表' if not ref else '2024 年経済構造実態調査 · 2024 年基礎調査反映再集計 · 参考表'
   register(S,k,title,'日本经济产业省 / 总务省统计局')
  else:register(S,k,'第 73 回日本统计年鉴 9-3 · 2021 年经济普查，4 人以上、非个人经营')
  w=openpyxl.load_workbook(ROOT/k,data_only=True,read_only=True)
  if not older:
   sheet=w['第１表']
   t=' '.join(str(x) for r in w['留意事項'].values for x in r if x)
   assert '従業者数' in t and '6月1日' in t and '実績' in t
   sectorrows=[(v[3],int(v[2]),i,v[4],v[5:11]) for i,v in enumerate(sheet.iter_rows(min_row=10,values_only=True),10) if v[3] in SECTORS]
   assert len(sectorrows)==(25 if ref else 100)
  else:
   sheet=w.active
   assert '４人以上' in sheet['A4'].value
   sectorrows=[(code,2020,i,v[0],(v[3],v[4],None,None,v[5],v[6])) for code,(i,v) in zip(SECTORS,enumerate(sheet.iter_rows(min_row=11,max_row=35,values_only=True),11))]
  for code,yr,r,local,vals in sectorrows:
   name=SECTORS[code]
   assert all(type(v) in (float,int) and math.isfinite(v) for v in vals if v is not None) and min(vals[0],vals[1],vals[4])>=0,(k,code,yr)
   assert None not in (vals[0],vals[1],vals[4],vals[5])
   category='旧调查·规模门槛' if older else '基准调整参考版' if ref else '原表·2025 调查时序'
   records.append(dict(code=code,name=name,local=local,establishment_year=yr+1,account_year=yr,establishments=vals[0],employees=vals[1],payroll=vals[2],inputs=vals[3],shipments=vals[4],value_added=vals[5],kind=category,source=k,locator=sheet.title+'!'+('D' if older else 'F')+str(r)+':'+('G' if older else 'K')+str(r)))
   if older:continue
   for j,suffix in enumerate(['事业所','从业人员','人力费用及派遣费','原材料燃料电力等使用额','出货额等','增加值']):
    unit='处' if j==0 else '人' if j==1 else '百万日元'
    rows.append([8,name+'·'+suffix,unit,yr+1 if j<2 else yr,'6月1日' if j<2 else '自然年',vals[j],k,'第１表!'+get_column_letter(j+6)+str(r),category])
  w.close()
 assert len(records)==150
 for key in {(v['source'],v['account_year']) for v in records}:
  group=[v for v in records if (v['source'],v['account_year'])==key]
  assert len(group)==25 and group[0]['code']=='0000'
  for metric in ['employees','establishments','shipments','value_added']:
   diff=sum(z[metric] for z in group[1:])-group[0][metric]
   assert abs(diff)<=(12 if metric in ('shipments','value_added') else 0),(key,metric,diff)
 writecsv(OUT/'jp_manufacturing.csv',records)
 return records
CROPS=[('穀類','谷物',13),('穀類_米','大米',15),('穀類_小麦','小麦',18),('豆類','豆类',28),('豆類_大豆','大豆',29),('野菜','蔬菜',31),('果実','水果',34),('肉類','肉类',38),('鶏卵','鸡蛋',44),('牛乳及び乳製品','乳制品',45),('魚介類','鱼贝类',59),('海藻類','海藻',64),('油脂類','油脂',70),('合計','合计',84)]
COLUMNS=[(2,'生产','output_kt','千吨'),(3,'进口','imports_kt','千吨'),(4,'出口','exports_kt','千吨'),(5,'库存增减','stock_delta_kt','千吨'),(6,'国内消费去向','domestic_kt','千吨'),(17,'人均净食物供应量','net_kg','千克/人年'),(19,'供给热量','kcal','千卡/人日'),(20,'供给蛋白质','protein_g','克/人日'),(21,'供给脂肪','fat_g','克/人日')]
def balance(S,rows):
 records=[]
 for year in range(2021,2026):
  past=year<2024
  if past:
   k='food'+str(year-2000)+'.csv'
   register(S,k,f'食料需給表 · {year} 年度確定値 · 表 3','日本农林水产省')
   raw=list(csv.reader((ROOT/k).read_text('cp932').splitlines()))
   assert '確定値' in raw[2][1] and str(year-2018).translate(str.maketrans('123456','１２３４５６'))+'年度' in raw[2][1]
   assert all(word in raw[11][n-1] for n,word in [(2,'生産量'),(3,'輸入量'),(4,'輸出量'),(5,'在庫'),(6,'消費仕向量'),(17,'純食料'),(19,'熱量'),(20,'たんぱく質'),(21,'脂質')])
   keyed={r[0]:(n,r) for n,r in enumerate(raw,1) if r}
  else:
   k='food25.xlsx';ws=book(k).worksheets[2025-year]
   assert 'R'+str(year-2018) in ws.title
  for local,item,row in CROPS:
   total=local=='合計';category='概算' if year==2025 else '确定值'
   if past:rid,data=keyed[local]
   else:rid=row;assert local.split('_')[-1] in re.sub(r'\s','',''.join(str(c.value or '') for c in ws[row][:4]))
   record=dict(year=year,commodity=item,local=local,status=category,source=k,row=rid)
   for idx,label,field,unit in COLUMNS:
    if total and idx<19:continue
    if past:
     v=data[idx-1].replace(',','').strip()
     if v in ['','***','-']:continue
     v=float(v) if '.' in v else int(v)
     loc=get_column_letter(idx)+str(rid)
    else:
     c=ws.cell(row=row,column=idx+3)
     v=c.value;loc=ws.title.strip()+'!'+c.coordinate
    assert type(v) in (int,float) and math.isfinite(v),(k,local,label,v)
    record[field]=v
    if past or total or idx not in (2,3,4,6,19):
     rows.append([9,'平衡表·'+item+'·'+label,unit,year,FY,v,k,loc,category])
   if not total:
    delta=record['output_kt']+record['imports_kt']-record['exports_kt']-record['stock_delta_kt']-record['domestic_kt']
    if item in ('谷物','大米'):
     if not past:
      assert '政府売却数量' in ''.join(str(c.value) for c in ws[90])
      assert delta==ws['I'+str(row+1)].value and delta==ws['J'+str(row+1)].value
     else:assert delta>0
    else:assert abs(delta)<=2,(item,year,delta)
    record['balance_gap_kt']=delta
    record['gap_note']=('主管部门表外列示的饲料用米' if not past else '正文各列复算差额，未当作独立观测') if item in ('谷物','大米') else '折算到千吨的尾差'
   records.append(record)
 assert len(records)==70
 for y in range(2021,2026):
  pair=[r['balance_gap_kt'] for r in records if r['year']==y and r['commodity'] in ['谷物','大米']]
  assert len(pair)==2 and pair[0]==pair[1]
 writecsv(OUT/'jp_food_balance.csv',records)
 return records
def expand(S,rows):
 industrial=industry(S,rows);food=balance(S,rows)
 (OUT/'production.js').write_text('const PRODUCTION='+dump(dict(industry=industrial,balance=food))+';',encoding='utf8')

