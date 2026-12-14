import json,math,sys
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent

def validate():
 p=json.loads((ROOT/'profile.json').read_text(encoding='utf8')); f=json.loads((ROOT/'facts.json').read_text(encoding='utf8'))
 assert p['id']=='CZE' and [s['domain'] for s in p['sections']]==list(range(1,16))
 ids={s['id'] for s in p['sources']}
 assert {'flood','help','tornado'}<=ids
 for s in p['sources']: assert urlsplit(s['url']).scheme=='https'
 assert len(p['series'])==196 and sum(len(s['values']) for s in p['series'])==991
 # Compare every observation and its provenance with the versioned extraction.
 published={s['name']:s for s in p['series']}
 extracted={s['name']:s for s in f['series']}
 assert len(published)==len(p['series']), 'duplicate published series name'
 assert len(extracted)==len(f['series']), 'duplicate extracted series name'
 assert published.keys()==extracted.keys(), 'published/extracted series coverage differs'
 for name,raw in extracted.items():
  assert published[name]==raw, ('published series differs from facts.json',name)
 for s in p['sources']:
  assert s['sha256']==f['hashes'].get(s['id']), ('source hash differs',s['id'])
 # Eurostat demographic balance uses identical natural-year accounting.
 def values(name): return published[name]['values']
 births=values('欧盟口径活产人数')
 deaths=values('欧盟口径死亡人数')
 natural=values('欧盟口径人口自然变动')
 migration=values('欧盟口径净迁移及统计调整')
 growth=values('欧盟口径人口总变动')
 assert births.keys()==deaths.keys()==natural.keys()==migration.keys()==growth.keys()
 for year in births:
  assert births[year]-deaths[year]==natural[year], ('natural population balance',year)
  assert natural[year]+migration[year]==growth[year], ('total population balance',year)
 for s in p['series']:
  assert s['source'] in ids and s['domain'] in range(1,16)
  assert all(y in [str(x) for x in range(2021,2027)] and math.isfinite(v) for y,v in s['values'].items())
 for s in p['sections']+p['cases']: assert s['text'] and s['limit'] and set(s['sources'])<=ids
 assert all(any(s['domain']==d and len(s['values'])>=4 for s in p['series']) for d in range(1,16))
 print('CZE',len(ids),'sources',len(p['series']),'series',991,'observations','15 domains, cases',len(p['cases']))
 print('All 196 series and 991 observations match facts.json, including provenance and source hashes.')
 print('Births minus deaths and natural change plus net migration reconcile in all',len(births),'years.')
validate()

