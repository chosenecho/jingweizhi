"""Lightweight display anchors. These are cartographic label positions, not facility locations."""
from src.jingweizhi.geography.regions import *
import sqlite3
def local():
 fs=json.loads((OUT/'jp_municipal.geojson').read_bytes())['features']
 anchor={};pref=collections.defaultdict(list);names={}
 for f in fs:
  p=f['properties']
  g=shape(f['geometry'])
  largest=max(sh.get_parts(g),key=lambda x:x.area)
  a=largest.representative_point()
  anchor[p['code']]=[round(a.x,5),round(a.y,5),*map(lambda x:round(x,5),largest.bounds)]
  pref[p['pref']].append(largest)
 for c,parts in pref.items():
  # clip to populous/mainland view when selecting a prefecture. Islands are still searchable.
  residents=sorted((f['properties'] for f in fs if f['properties']['pref']==c),key=lambda p:p['pop2025'] or 0,reverse=True)
  pts=[anchor[a['code']][:2] for a in residents]
  total=sum(a['pop2025'] or 0 for a in residents)
  x=sum(pt[0]*(p['pop2025'] or 0) for p,pt in zip(residents,pts))/total
  y=sum(pt[1]*(p['pop2025'] or 0) for p,pt in zip(residents,pts))/total
  center=min(pts,key=lambda pt:abs(pt[0]-x)+abs(pt[1]-y))
  fit=sh.total_bounds([g for g in parts if g.distance(sh.Point(center))< (3.9 if c=='JP-01' else 1.86)])
  anchor[c]=[round(a,5) for a in (*center,*fit)]
 for r in csv.DictReader((OUT/'jp_historical_codes.csv').open(encoding='utf-8-sig')):
  names.setdefault(r['code2025'],[]).append([r['code2000'],r['alias']])
 (OUT/'place-labels.js').write_text('const PLACES='+dump(dict(anchors=anchor,names=names))+';',encoding='utf8')
if __name__=='__main__':local()
