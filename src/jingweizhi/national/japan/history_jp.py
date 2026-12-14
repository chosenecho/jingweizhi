"""Japan: historical resilience evidence and public national-account definitions."""
from src.jingweizhi.national.japan.supplement import *
import fitz
def public_series(S,rows):
 k='defannual.pdf'
 register(S,k,'2026 年防卫白皮书 资料 10 · 历年初始预算','日本防卫省')
 t=' '.join(fitz.open(ROOT/k)[54].get_text().split())
 for y in range(2021,2027):
  r=t.split('（'+str(y)+'）',1)[1].replace('△','-').replace(',','').split()[:15]
  assert len(r)==15
  for offset,cat in [(5,'上栏'),(10,'下栏')]:
   assert abs(float(r[offset])/float(r[0])*100-float(r[offset+2]))<.001
   assert abs(float(r[offset])/float(r[1])*100-float(r[offset+3]))<.01
   for j,name,unit in [(0,'防卫相关经费·初始预算','亿日元'),(2,'初始预算占当初预测GDP','%'),(3,'初始预算占一般会计支出','%')]:
    rows.append([13,name+'·白皮书'+cat,unit,y,FY,float(r[offset+j]),k,'PDF 55 · '+str(y)+' '+cat,'初始预算'])
 register_manual(S,'oda-history','https://www.mofa.go.jp/mofaj/gaiko/oda/shiryo/jisseki.html','OECD/DAC 主要援助国 ODA 实绩 · 表1')
 register_manual(S,'oda-ratio','https://www.mofa.go.jp/mofaj/gaiko/oda/files/100831263.pdf#page=7','开发合作白皮书 图Ⅱ-6')
 register_manual(S,'treaty','https://www.mofa.go.jp/mofaj/gaiko/treaty/pdfs/A-S38%283%29-237.pdf#page=1','日本国とアメリカ合衆国との間の相互協力及び安全保障条約')
 register_manual(S,'epa','https://www.mofa.go.jp/mofaj/gaiko/fta/','日本经济伙伴关系协定生效情况')
 for y,v in enumerate([17636,17500,19600,16494,16218],2021):
  rows.append([15,'ODA赠款等值','百万美元',y,CY,v,'oda-history','图1数据表 · 日本','人工摘录·暂定整数' if y==2025 else '人工摘录·整数'])
 for y,v in enumerate([.34,.39,.44,.37,.35],2021):
  rows.append([15,'ODA赠款等值占GNI','%',y,CY,v,'oda-ratio' if y<2024 else 'mofa','图Ⅱ-6' if y<2024 else '正文第4点','人工摘录·暂定' if y==2025 else '人工摘录'])
def register_manual(S,k,url,title):
 S[k]=dict(url=url,time=None,sha256=None,org='日本外务省',title=title,license='官网人工核读，2026-12-14；未缓存原件。仅转录公开事实。')
def cases(S):
 for k,title,org in [
  ('noto.pdf','能登半島地震 · 応急仮設住宅等の入居状況の推移，2026-12-01','石川县'),
  ('flood.pdf','2018 年 7 月豪雨受灾报告，2019-01-09 · 第 4 页','日本内阁府'),
  ('typhoon','令和 2 年版防灾白皮书 · 东日本台风','日本内阁府'),
  ('kobe','阪神・淡路大震災の概要','日本内阁府'),
  ('kumamoto.pdf','2016 年熊本地震复兴进度，2026 年 4 月 · PDF 第 3 页','熊本县'),
  ('evac.pdf','东日本大地震全国避难人数，2026-12-04 · 第 1 页','日本复兴厅'),
  ('rehab.pdf','復興の現状と今後の取組，2026 年 11 月 · PDF 第 3 页','日本复兴厅'),
  ('historical.pdf','日本の食文化の変遷 · PDF 第 17 页','日本农林水产省')]:register(S,k,title,org)
 def page(k,n=0):return ' '.join(fitz.open(ROOT/k)[n].get_text().split())
 assert '6,767' in page('flood.pdf',3) and '47,800' in page('kumamoto.pdf',2)
 assert '6,434' in soup('kobe').get_text() and '3,273' in soup('typhoon').get_text()
 t=page('noto.pdf').split('入居人数 令和6年1月',1)[1]
 data=[]
 for y,m,num in re.findall(r'令和(\d+)年(\d+)月 ([\d,★ ]+)',t):
  v=[int(i.replace('★','').replace(',','')) for i in num.split() if i!='★']
  assert len(v)==9 and v[2]+v[4]+v[6]==v[8] and v[1]+v[3]+v[5]==v[7]
  data.append(dict(month=f'{int(y)+2018}-{int(m):02}',built_people=v[2],leased_people=v[4],public_people=v[6],homes=v[7],people=v[8],source='noto.pdf'))
 assert len(data)==35 and max(r['people'] for r in data)==21935 and data[-1]['people']==12471
 # January lacks a category breakdown; publish the aggregate separately from blank components.
 data.insert(0,dict(month='2024-01',built_people=None,leased_people=None,public_people=None,homes=0,people=0,source='noto.pdf'))
 writecsv(OUT/'jp_noto_rehousing.csv',data)
 evacs=[]
 t=normalize(page('rehab.pdf',2))
 vals=re.findall(r'約([0-9.]+)万人',t.split('時点避難者数')[-1])[:16]
 assert len(vals)==16 and vals[0]=='47' and '822' in normalize(page('evac.pdf'))
 for y,v in enumerate(vals,2011):
  evacs.append(dict(month=str(y)+('-03' if y==2011 else '-04' if y<=2022 else '-05'),people=round(float(v)*10000),source='rehab.pdf',note='震后第3天 · 六县约数' if y==2011 else '约数'))
 evacs.append(dict(month='2026-11',people=25000,source='evac.pdf',note='约数，涉及全国822个市区町村'))
 writecsv(OUT/'jp_evacuation.csv',evacs)
 entries=[
  ['1940 年代','配给制度与学校供餐','战时大米等食品实行票证分配，战后学校供餐中出现了牛奶和面包。要衡量配给的实际效果，需要家庭领到的数量和儿童营养数据。今天的自给率无法回答当时的短缺何时结束。',['historical.pdf']],
  ['1960 年','日美条约的历史基线','日美签署相互合作及安全保障条约，条约文本可以用来确认双方约定的制度框架。比较历年财政投入应另查决算，不从条约文字推断现实行动。',['treaty']],
  ['1995 年','阪神・淡路大地震','日本内阁府采用消防厅截至 2005 年 12 月 22 日的统计，死亡 6,434 人，约 10.5 万栋住宅全毁。记录日期比灾害晚十年，适合检验灾损数字何时趋稳，不能直接和其他事件的首日通报比较。',['kobe']],
  ['2011 至 2026 年','东日本大地震后，安置结束与离家状态分离','复兴厅记录的避难人数从震后第 3 天六县约 47 万降至 2026 年 11 月全国约 2.5 万。临时住宅供给在 2026 年 4 月末结束，此后仍有避难者分布在 822 个市区町村。统计范围、住房制度与避难者身份分别变化，不能据此推算返乡率。',['rehab.pdf','evac.pdf']],
  ['2016 至 2023 年','熊本地震后的长期住房支持','2017 年 5 月末，熊本县临时住宅入住数达到 20,255 户、47,800 人的高点。到 2023 年 3 月末，法定临时住宅供给结束，少数家庭仍需地方安排接续支持。临时措施的终止日期不等于每户完成住房重建的日期。',['kumamoto.pdf']],
  ['2018 年 7 月','西日本暴雨的损失口径','2019 年 1 月 9 日内阁府报告登记住宅全毁 6,767 栋、半毁 11,243 栋。原件标为快报，统计的是受损住宅，不能将栋数当作流离失所的家庭数。',['flood.pdf']],
  ['2019 年 10 月','东日本台风的应急安置','防灾白皮书记载，避难所人数峰值超过 23.7 万人，14 个都县的 390 个市区町村适用灾害救助法。消防厅截至 2020 年 4 月 10 日记录住宅全毁 3,273 栋。应急避难人数和灾后需要长期住房的人数分属不同统计。',['typhoon']],
  ['2018 与 2022 年','区域经贸协定的时间点','日本外务省将 CPTPP 和 RCEP 生效时间分别列为 2018 年 12 月和 2022 年 1 月。对照海关年表可以确定贸易统计处于哪个制度阶段，汇率和商品价格也会改变以日元计价的进出口额。不能仅凭同期涨跌估算协定效果。',['epa']],
  ['2024 至 2026 年','能登半岛地震后的临时住宅','石川县按月公布建造型、租赁型和公营住宅三类入住人数。总人数高点在 2024 年 11 月，总户数高点则在 2025 年 1 月。下方曲线仅含地震安置对象，另表统计的奥能登暴雨没有并入。退住可能意味着迁居或其他安排。',['noto.pdf']]
 ]
 cases=[dict(date=d,title=a,text=b,sources=c) for d,a,b,c in entries]
 (OUT/'jp_cases.json').write_text(dump(cases),encoding='utf8')
 (OUT/'recovery.js').write_text('const RECOVERY='+dump(dict(noto=data,east=evacs,cases=cases))+';',encoding='utf8')
if __name__=='__main__':cases({});public_series({},[])

