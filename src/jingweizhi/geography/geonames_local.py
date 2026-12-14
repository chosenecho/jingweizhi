"""Entity names and alternate spellings. Do not use statistical aliases to resolve borders."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import sys
sys.path.insert(0,str(WORKSPACE_ROOT/'.deps'))
import pycountry
from babel import Locale
from babel.core import get_global,UnknownLocaleError
from functools import lru_cache
from collections import defaultdict

@lru_cache(None)
def localized(lang):
 try:return Locale.parse(lang).territories
 except (ValueError,UnknownLocaleError):return {}
def names(entities,wb):
 languages=get_global('territory_languages')
 titles=defaultdict(set)
 override={'KOR':'韩国','PRK':'朝鲜','CHI':'海峡群岛','XKX':'科索沃','SOL':'索马里兰','CYN':'北塞浦路斯','GIB':'直布罗陀','KAS':'锡亚琴冰川','ATC':'阿什莫尔和卡捷群岛','PSE':'巴勒斯坦'}
 for iso,v in entities.items():
  item=pycountry.countries.get(alpha_3=iso)
  a2=item.alpha_2 if item else None
  if a2:
   native=sorted(((n,info) for n,info in languages.get(a2,{}).items() if info.get("official_status") in ("official","de_facto_official")),key=lambda r:(-r[1].get("population_percent",0),r[0]))
   primary=None
   for ln,attr in native:
    label=localized(ln).get(a2)
    if label:
     titles[iso].add((ln,label))
     if not primary:primary=label
   v[0]=override.get(iso,localized("zh_Hans").get(a2,v[0]))
   v[1]=localized("en").get(a2,v[1]);v[2]=primary or v[1]
   for ln in ['zh_Hans','en','fr','es','de','ja','ko','ar','ru','pt','it','he','id']:
    label=localized(ln).get(a2)
    if label:titles[iso].add((ln,label))
   titles[iso].add(('ISO2',a2))
  else:v[0]=override.get(iso,v[0]);v[2]=v[2] or v[1]
  if iso in wb:titles[iso].add(('WB',wb[iso]['name']))
 for k,labels in {
  'USA':['美国','美利坚合众国','United States of America','US','U.S.','U.S.A.'],
  'JPN':['日本国','にほん','にっぽん','Nihon','Nippon'],
  'KOR':['South Korea','ROK','대한민국','한국','大韩民国'],
  'GBR':['United Kingdom','UK','大不列颠及北爱尔兰联合王国'],
  'PHL':['Pilipinas','Republika ng Pilipinas','菲律宾共和国'],
  'ISR':['מדינת ישראל','以色列国'],'NZL':['Aotearoa'],
  'MMR':['Burma'],'TLS':['East Timor'],'SWZ':['Swaziland'],'CZE':['Czech Republic'],
  'TUR':['Turkey','Türkiye'],'MKD':['Macedonia'],'CPV':['Cape Verde']
 }.items():
  if k in entities:titles[k].update(('别名',n) for n in labels)
 return [(e,k,v) for e,ls in sorted(titles.items()) for k,v in sorted(ls) if v]

