"""Compile acquired directory facts, preserving source/version boundaries. Offline only."""
from src.jingweizhi.common.paths import ROOT as PROJECT_ROOT
import csv,json,re,hashlib,collections
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin
ROOT=PROJECT_ROOT
RAW=ROOT/'research/expansion'
def compile_records(site):
 from src.jingweizhi.indicators.build import parse
 world=parse(Path(site)/'nations.js');allowed=set(world['ent']);records=[];sources={}
 def source(key,title,date,note,license):
  meta=json.loads((RAW/(key+'.meta.json')).read_text('utf8'));path=RAW/(key+('.json' if key=='ports' else '.raw'))
  if not path.exists():path=RAW/(key+'.json')
  assert hashlib.sha256(path.read_bytes()).hexdigest()==meta['sha256']
  sources[key]={**meta,"title":title,"date":date,"note":note,"license":license}
 source('airports','OurAirports','2026-12-14 获取快照','社区数据库，类型沿用原表，不保证运营状态或穷尽。选取大型和中型机场，非完整民航机场统计。','Public Domain，https://ourairports.com/data/')
 source('power','WRI Global Power Plant Database','v1.3.0 系列历史库，2022 年起停止维护','历史发电设施，不表示当前装机或运行。原表部分数据年份早于2019，不据此形成国家实力排名。','CC BY 4.0，https://github.com/wri/global-power-plant-database')
 source('ports','NGA WPI / Esri 镜像','日期未知，镜像服务名称含 2017','原始 NGA 下载被 503 拦截，使用标记 Public Domain 的 Esri 镜像。镜像虽有更新但数据有效年无法核定。港点可能包含锚地，不表示完整商业港口总数。','Public Domain，https://www.arcgis.com/home/item.html?id=b04b76b94059436e93757c301c10026c')
 iso=list(csv.DictReader((RAW/'iso.raw').open(encoding='utf-8-sig')));two={r['ISO3166-1-Alpha-2']:r['ISO3166-1-Alpha-3'] for r in iso};names={}
 for r in iso:
  for k in ['CLDR display name','official_name_en','UNTERM English Short','UNTERM English Formal']:
   if r[k]:names[r[k].casefold()]=r['ISO3166-1-Alpha-3']
 names.update({k.casefold():v for k,v in {'Wallis and Futuna':'WLF','Burma':'MMR','Congo (Brazzaville)':'COG','Congo (Kinshasa)':'COD',"Cote D\'Ivoire":'CIV','Curacao':'CUW','Falkland Islands (Islas Malvinas)':'FLK','Federated States of Micronesia':'FSM','Johnson Atoll':'UMI','Macau':'MAC','Midway Islands':'UMI','Reunion':'REU','Saint Helena, Ascension, and Tristan da Cunha':'SHN','Saint Vincent and the Grenadines (Windward Islands)':'VCT','South Georgia and South Sandwich Islands':'SGS','Svalbard':'SJM','The Bahamas':'BHS','The Gambia':'GMB','Turkey':'TUR','United Kingdom':'GBR','United States':'USA','Wake Island':'UMI'}.items()})
 omitted=collections.Counter()
 def add(key,id,kind,name,host,region,detail,user=None,url=None):
  if host not in allowed:omitted[host or 'UNKNOWN']+=1;return
  s=sources[key];records.append(dict(id=key+':'+str(id),category=kind,name=name.strip(),host=host,region=region or '未标注',user=user,arrangement=detail,source=key,source_url=url or s['url']))
 for r in csv.DictReader((RAW/'airports.raw').open(encoding='utf8')):
  if r['type'] not in ['large_airport','medium_airport']:continue
  add('airports',r['id'],'机场',r['name'],two.get(r['iso_country']),r['municipality'],('大型机场' if r['type']=='large_airport' else '中型机场')+' · '+r['ident']+' · '+('定期航班标记 yes' if r['scheduled_service']=='yes' else '无定期航班标记'))
 for r in csv.DictReader((RAW/'power.raw').open(encoding='utf8')):
  add('power',r['gppd_idnr'],'能源设施',r['name'],r['country'],'国家尺度',r['primary_fuel']+' · 原库容量 '+r['capacity_mw']+' MW · 历史记录')
 for r in json.loads((RAW/'ports.json').read_text('utf8')):
  assert r['Country_Code'].casefold() in names,r['Country_Code']
  add('ports',str(r['World_Port_Index_Number'])+'-'+str(r['OBJECTID']),'港口',r['Main_Port_Name'],names[r['Country_Code'].casefold()],r['Region_Name'],str(r['Harbor_Type'] or '类型未知')+' · '+str(r['Harbor_Size'] or '规模未知'))
 for key,title,url in [('raf','英国皇家空军','https://www.raf.mod.uk/our-organisation/stations/'),('nato','北约','https://www.nato.int/en/about-us/organization/nato-member-countries'),('nasa','NASA','https://www.nasa.gov/nasa-centers-and-facilities/')]:
  source(key,title,'2026-12-14 获取；不含实时状态','从机构官方目录提取名称与公开关联，不推断权属或实时运营情况。','公开事实整理，原站内容版权保留')
 b=BeautifulSoup((RAW/'raf.raw').read_bytes(),'html.parser');seen=set()
 for a in b.find_all('a',href=True):
  href=a['href'];name=a.get_text(' ',strip=True)
  if not re.fullmatch('/our-organisation/stations/[^/]+/',href) or href in seen:continue
  seen.add(href);host={'raf-akrotiri':'CYP','raf-gibraltar':'GIB','ascension-island-base':'SHN','mount-pleasant-complex':'FLK'}.get(href.split('/')[-2],'GBR')
  add('raf',href,'军事基地',name,host,'国家或属地尺度','英国官方驻地目录 · 使用安排未细分','GBR',urljoin(sources['raf']['url'],href))
 for area in ['na','nea','ea','ma','wa']:
  key='jgsdf_'+area;p=RAW/(key+'.raw');u='https://www.mod.go.jp/gsdf/station/'+area+'/'
  (RAW/(key+'.meta.json')).write_text(json.dumps(dict(url=u,status=200,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),retrieved='2026-12-14')),encoding='utf8')
  source(key,'日本陆上自卫队','2026-12-14 获取','官方方面队目录，抽取驻屯地和分屯地名称，不显示精确地址、坐标或联系方式。','公开事实整理，原站内容版权保留')
  b=BeautifulSoup(p.read_bytes(),'html.parser')
  for a in b.select('a.c-link-card04__link'):
   paragraphs=a.find_all('p');name=paragraphs[0].get_text(' ',strip=True) if paragraphs else ''
   if not re.search('(駐屯地|分屯地)$',name):continue
   loc=paragraphs[2].get_text(' ',strip=True) if len(paragraphs)>2 else ''
   loc=re.sub(r'〒[\d-]+\s*','',loc);city=re.match(r'.+?[市区郡町村]',loc)
   add(key,a.get('href',name),'军事基地',name,'JPN',city.group() if city else '地区未提取','日本陆上自卫队驻地 · 权属未细分','JPN',urljoin(u,a.get('href','')))
 b=BeautifulSoup((RAW/'nato.raw').read_bytes(),'html.parser');text=b.get_text(' ',strip=True).split('Alphabetical list of NATO member countries')[-1].split('How each country became')[0]
 members=re.findall(r'([A-Za-züé\s]+?)\s+(19\d{2}|20\d{2})',text);assert len(members)==32,len(members)
 names.update({'the netherlands':'NLD','czechia':'CZE','türkiye':'TUR','north macedonia':'MKD'})
 for name,year in members:
  country=names.get(name.strip().casefold());assert country,name
  add('nato',country,'国际组织','北大西洋公约组织',country,'—',year+' 年加入 · 来源页更新于 2024-03-11')
 b=BeautifulSoup((RAW/'nasa.raw').read_bytes(),'html.parser');seen=set()
 for a in b.select('main a[href]'):
  name=a.get_text(' ',strip=True);url=a['href']
  if not any(t in name for t in ['Center','Facility','Laboratory']):continue
  if not url.startswith('https://www.nasa.gov/') or 'All NASA' in name or url in seen:continue
  seen.add(url)
  # NASA page contains duplicate navigation and body cards using alternate URLs.
  canonical=url.split('/')[3];aliases={'nasas-langley-research-center':'langley','marshall-space-flight-center':'marshall','stennis-space-center':'stennis'};canonical=aliases.get(canonical,canonical)
  if any(r['id']=='nasa:'+canonical for r in records):continue
  add('nasa',canonical,'科研中心',name,'USA','国家尺度','NASA 中心或设施目录，包含支撑机构',url=url)
 for key,title in [('canada_bases','加拿大国防部'),('jaxa','JAXA')]:
  source(key,title,'2026-12-14 获取','机构官方名录。加拿大仅提取国内基地和驻地，略去医疗和支援单位。JAXA略去海外办公室。','公开事实整理，原站内容版权保留')
 b=BeautifulSoup((RAW/'canada_bases.raw').read_bytes(),'html.parser')
 for tr in b.select('tbody tr'):
  cells=tr.find_all('td')
  if len(cells)<3:continue
  name=cells[0].get_text(' ',strip=True);province=cells[2].get_text(' ',strip=True);a=cells[0].find('a')
  if province=='International' or not re.search(r'Base|Station',name):continue
  add('canada_bases',name,'军事基地',name,'CAN',province,'加拿大国防部基地或驻地 · 权属未细分','CAN',urljoin(sources['canada_bases']['url'],a['href']) if a else None)
 b=BeautifulSoup((RAW/'jaxa.raw').read_bytes(),'html.parser');seen=set()
 for a in b.find_all('a',href=True):
  url=a['href'];name=' '.join(a.get_text(' ',strip=True).split())
  if not re.fullmatch(r'https://global.jaxa.jp/about/centers/[^/]+/index.html',url) or 'Details' in name or url in seen:continue
  seen.add(url);add('jaxa',url,'科研中心',name,'JPN','国家尺度','JAXA 中心、试验设施或办公室',url=url)
 for area in ['north','center','centerkanto','west','south']:
  key='jasdf_'+area
  source(key,'日本航空自卫队','2026-12-14 获取','官方区域基地表，仅抽取名称和城市尺度，不收录精确坐标、街道、电话、部署与人员。','公开事实整理，原站内容版权保留')
  b=BeautifulSoup((RAW/(key+'.raw')).read_bytes(),'html.parser')
  for tr in b.select('table tr'):
   cells=tr.find_all('td',recursive=False)
   if len(cells)!=4:continue
   name=cells[0].get_text(' ',strip=True)
   if not name:continue
   name=name.strip('()（）');loc=cells[1].get_text(' ',strip=True);loc=re.sub(r'〒[\d-]+\s*','',loc);city=re.match(r'.+?[市区郡町村]',loc)
   a=cells[0].find('a');u=urljoin(sources[key]['url'],a['href']) if a and a.get('href') else sources[key]['url']
   if any(r['source'].startswith('jasdf_') and r['name']==name for r in records):continue
   add(key,name,'军事基地',name,'JPN',city.group() if city else '国家尺度','日本航空自卫队基地或分屯基地 · 权属未细分','JPN',u)
 source('jmsdf_org','日本海上自卫队','2026-12-14 获取','官方组织目录中明确带基地名称的条目。组织目录不等于完整设施名录，不把航空群等部队直接当作基地。仅国家尺度，不含部署或详细地址。','公开事实整理，原站内容版权保留')
 b=BeautifulSoup((RAW/'jmsdf_org.raw').read_bytes(),'html.parser');seen=set()
 for a in b.select('a[href]'):
  name=a.get_text(' ',strip=True);href=a['href']
  if not re.search(r'(航空基地|基地隊|基地分遣隊)$',name) or href in seen:continue
  seen.add(href)
  add('jmsdf_org',href,'军事基地',name,'JPN','国家尺度','日本海上自卫队官方目录基地关联条目 · 权属及使用安排未细分','JPN',urljoin(sources['jmsdf_org']['url'],href))
 crs=json.loads((RAW/'x-leads/crs-table.json').read_text('utf8'))
 crs_sha=hashlib.sha256((RAW/'x-leads/crs.pdf').read_bytes()).hexdigest()
 sources['crs_2024']=dict(title='美国国会研究处 R48123 附录B',url='https://www.congress.gov/crs_external_products/R/PDF/R48123/R48123.1.pdf',date='2024-07-10',retrieved='2026-12-14',sha256=crs_sha,license='美国政府作品，报告声明在美国不受版权保护。仅整理 CRS 自编事实表。',note='历史选录128处海外基地或使用地点，非当前全球总数。含持久与非持久使用地点。持久按报告定义为至少15年连续使用或控制，不代表当前部署。国家或地区尺度，权属未细分。')
 assert [r['number'] for r in crs]==list(range(1,129))
 for r in crs:
  assert r['persistent'] in ('Yes','No') and r['host_code']
  add('crs_2024',r['number'],'军事基地',r['name'],r['host_code'],'国家或地区尺度','美国管理或使用的海外基地/地点 · 2024历史选录 · '+('报告列为持久使用' if r['persistent']=='Yes' else '报告列为非持久使用')+' · 权属未细分','USA',sources['crs_2024']['url']+'#page='+str(65 if r['number']<=32 else 66 if r['number']<=66 else 67 if r['number']<=99 else 68 if r['number']<=123 else 69))
 ids=[r['id'] for r in records];assert len(ids)==len(set(ids))
 result=dict(records=records,sources=sources,omitted=dict(omitted),retrieved='2026-12-14',scope='延续原实体范围。各库收录条件、年代和覆盖不同，数量不能作实力排名。军事设施尚无全球完整名录。')
 return result
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('site',type=Path);a=p.parse_args();d=compile_records(a.site);(ROOT/'data/curated/directory-source.json').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf8');print(collections.Counter(r['category'] for r in d['records']),len(d['records']),len(set(r['host'] for r in d['records'])))





