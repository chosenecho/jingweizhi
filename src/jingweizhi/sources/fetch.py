from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import requests, pathlib, concurrent.futures,datetime,hashlib,json
p=(WORKSPACE_ROOT / 'evidence')
urls={k:'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_'+k+'.geojson' for k in ['50m_admin_0_map_units','10m_railroads','10m_roads']}
urls['d3']='https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js'
urls['license']='https://raw.githubusercontent.com/d3/d3/v7.9.0/LICENSE'
urls.update({'N02-25':'https://nlftp.mlit.go.jp/ksj/gml/data/N02/N02-25/N02-25_GML.zip','countries':'https://api.worldbank.org/v2/country?format=json&per_page=400','MLIT':'https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N02-2025.html'})
for y in range(21,25):
 urls[f'N02-{y}']=f'https://nlftp.mlit.go.jp/ksj/gml/data/N02/N02-{y}/N02-{y}_GML.zip'
urls['three']='https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.min.js'
urls['three_license']='https://cdn.jsdelivr.net/npm/three@0.160.0/LICENSE'
def get(k):
 import os
 if os.getenv("JING_OFFLINE") and not (p/k).exists():raise FileNotFoundError(p/k)
 p.mkdir(exist_ok=True,parents=True)
 f=p/k
 if f.exists() and (p/(k+'.meta')).exists():return
 try:
  r=requests.get(urls[k],timeout=90);r.raise_for_status()
  if '.' in k:assert len(r.json()[1])>0
  f.write_bytes(r.content)
  (p/(k+'.meta')).write_text(json.dumps(dict(url=r.url,time=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256=hashlib.sha256(r.content).hexdigest())))
  print(k,len(r.content),flush=True)
 except Exception as e:raise RuntimeError(k) from e
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(6) as pool:list(pool.map(get,urls))

