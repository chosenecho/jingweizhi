"""Additional civilian annual aggregates. Match industry and prefecture names, not table positions alone."""
from src.jingweizhi.national.japan.japan_extension import *
from src.jingweizhi.national.japan.supplement import normalize
import fitz,warnings
GOODS='谷物 蔬菜水果 其他农产品 畜产品 水产品 木材 薪炭 煤炭 金属矿 砂石 工业用非金属矿 钢铁 有色金属 金属制品 运输机械 运输机械部件 其他机械 水泥 其他窑业品 汽油 重油 其他石油 其他石油制品 液化石油气等 焦炭等煤制品 化学品 化肥 染料涂料等 纸及纸浆 纺织工业品 加工食品 食品工业品 日用品 橡胶木材等制成品 金属废料 其他废料 动植物制饲料与肥料 废弃物 弃土砂 运输容器 混装品'.split()
def latest(S,rows,areas):
 def put(d,n,u,y,k,loc,v,per='自然年',kind='确定值'):
  assert type(v) in (int,float),(k,n,v)
  rows.append([d,n,u,y,per,v,k,loc,kind])
 k='popvital25.xlsx';register(S,k,'令和７年人口動態統計 確定数 · 総覧 表 1','日本厚生劳动省')
 with warnings.catch_warnings():
  warnings.filterwarnings('ignore',message='Print area cannot be set')
  s=book(k).worksheets[0]
 assert '2025' in s['H5'].value
 for c,y in [('I',2024),('H',2025)]:
  for r,label in [(8,'出生数·日本人'),(11,'死亡数·日本人'),(17,'自然增减·日本人'),(24,'结婚登记'),(25,'离婚登记')]:
   loc=c+str(r);put(2,label,'人' if r<20 else '对',y,k,loc,s[loc].value)
  assert s[c+'8'].value-s[c+'11'].value==s[c+'17'].value
 k='fire25.pdf';register(S,k,'令和７年（１～１２月）における火災の状況 · 確定値 · 2026-12-08','日本总务省消防厅')
 page=''.join(fitz.open(ROOT/k)[6].get_text().split())
 for l,ja,x,u in [('火灾件数','出火件数は、',40887,'起'),('火灾死亡','死者数',1436,'人'),('火灾受伤','負傷者数',6047,'人'),('火灾受灾家庭','り災世帯数',19957,'户')]:
  assert ja+f'{x:,}' in page
  put(14,l,u,2025,k,'PDF 7 · 全国の概況 · '+ja.strip('は、'),x)
 mlit='日本国土交通省';byname={v['ja'][:-1]:code for code,v in areas.items() if code!='JP-01'}
 assert len(byname)==46
 prefrows=[];types=[];totals=[]
 for y in range(2021,2026):
  def file(stem):
   return stem+(str(y) if y<2025 else '')+'.xlsx'
  def load(stem):
   k=file(stem);s=book(k).active
   assert str(y) in str(s['A3'].value)
   register(S,k,'自動車輸送統計年報 '+str(y)+'年度 · '+s.title+' · '+str(s['A1'].value).strip(),mlit)
   return s
  vc=load('truckgoods');tc=load('truckgoods-km');vp=load('truckpref');tp=load('truckpref-km');bp=load('buspref')
  assert vc['C8'].value==vp['C9'].value and tc['C8'].value==tp['C9'].value
  assert '千トンキロ' in tc['O3'].value and '千トン' in vc['O3'].value
  for j,name in enumerate(GOODS,9):
   jp=normalize(vc['B'+str(j)].value or vc['A'+str(j)].value)
   assert jp==normalize(tc['B'+str(j)].value or tc['A'+str(j)].value)
   if y>2021:assert jp==types[j-9]['ja']
   loc='C'+str(j);a=vc[loc].value;b=tc[loc].value
   types.append(dict(year=y,commodity=name,ja=jp,thousand_tonnes=a,thousand_tkm=b,tonnes_source=file('truckgoods'),tkm_source=file('truckgoods-km'),cell=loc))
   put(4,'公路货运·'+name,'千吨',y,file('truckgoods'),loc,a,FY,'年度调查')
   put(4,'货运周转·'+name,'千吨公里',y,file('truckgoods-km'),loc,b,FY,'年度调查')
  for k,code,n,u in [('truckgoods','E8','营业货车运量','百万吨'),('truckgoods','P8','自用货车运量','百万吨'),('truckgoods-km','E8','营业货车周转量','百万吨公里'),('truckgoods-km','P8','自用货车周转量','百万吨公里')]:
   v=book(file(k)).active[code].value/1000
   put(4,n,u,y,file(k),code+' ÷ 1000',v,FY,'年报·单位换算')
  for measure,src in [('thousand_tonnes',vc),('thousand_tkm',tc)]:
   assert abs(sum(r[measure] for r in types if r['year']==y)-src['C8'].value)<=5
  assert vp['A9'].value==tp['A9'].value==bp['A8'].value=='全国計'
  slots={}
  for r in range(10,63):
   local=normalize(vp['B'+str(r)].value)
   assert local==normalize(tp['B'+str(r)].value)==normalize(bp['B'+str(r-1)].value),(y,r,local)
   code=byname.get(local)
   if code is None:
    assert local in '札幌 函館 旭川 室蘭 釧路 帯広 北見'.split(),local
    code='JP-01'
   slots.setdefault(code,[]).append(r)
  assert set(slots)==set(areas) and len(slots['JP-01'])==7
  metrics=[('truck_kt',vp,'C',0),('truck_ktkm',tp,'C',0),('bus_thousand',bp,'C',1),('bus_kpkm',bp,'D',1),('charter_thousand',bp,'K',1),('charter_kpkm',bp,'L',1)]
  def measure(js):
   output={}
   for name,sh,col,off in metrics:
    values=[sh[col+str(r-off)].value for r in js]
    assert all(type(v) in (int,float) and v>=0 for v in values),(y,js,name,values)
    output[name]=sum(values)
   return output
  for k,idx in sorted(slots.items()):
   prefrows.append(dict(code=k,year=y,**measure(idx),tonnes_source=file('truckpref'),tkm_source=file('truckpref-km'),bus_source=file('buspref'),truck_rows=','.join(str(x) for x in idx),bus_rows=','.join(str(x-1) for x in idx)))
  totals.append(dict(year=y,**measure([9])))
  for metric,_,_,_ in metrics:
   delta=sum(a[metric] for a in prefrows[-47:])-totals[-1][metric]
   assert abs(delta)<=9,(y,metric,delta)
 assert len(types)==205 and len(prefrows)==235
 writecsv(OUT/'jp_truck_goods.csv',types);writecsv(OUT/'jp_motor_pref.csv',prefrows);writecsv(OUT/'jp_motor_total.csv',totals)
 (OUT/'motor.js').write_text('const MOTOR='+dump(dict(goods=types,pref=prefrows,totals=totals))+';',encoding='utf8')

