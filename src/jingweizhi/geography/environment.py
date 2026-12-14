"""Japan land-use grid and recorded earthquakes, with a documented spatial filter."""
from src.jingweizhi.geography.terrain import *
import shapefile
from datetime import datetime,timezone
from rasterio.transform import from_origin
def landcover():
 archives=sorted(ROOT.glob('land????.zip'))
 assert len(archives)==176,len(archives)
 grid=np.zeros((26*120,34*80),dtype=np.uint8)
 names=['农用地','森林','建筑与交通','内陆水域','其他陆地']
 totals=np.zeros(5,dtype=np.int64)
 cells=0
 for k in archives:
  with zipfile.ZipFile(k) as z:
   raw=z.read(next(a for a in z.namelist() if a.lower().endswith('.dbf')))
  with shapefile.Reader(dbf=io.BytesIO(raw),encoding='cp932') as table:
   assert table.fields[1].name=='メッシュ' and table.fields[11].name=='海浜'
   for row in table.iterRecords():
    code,paddy,farm,forest,rough,built,road,rail,other,water,beach,sea,golf,outside=row
    v=[paddy+farm,forest,built+road+rail,water,other+rough+beach+golf]
    m=max(v)
    if m==0:continue
    assert min(v)>=0
    y=46*120-1-(int(code[:2])*80+int(code[4])*10+int(code[6]))
    x=(100+int(code[2:4])-121)*80+int(code[5])*10+int(code[7])
    assert 0<=x<grid.shape[1] and 0<=y<grid.shape[0] and not grid[y,x],(x,y,code)
    grid[y,x]=v.index(m)+1
    totals+=v;cells+=1
 print('L03-a',cells,totals/1e6,totals.sum()/1e6)
 assert 355000<totals.sum()/1e6<390000
 summary=[dict(id=i+1,category=n,area_km2=round(float(totals[i])/1e6,6),dominant_cells=int((grid==i+1).sum())) for i,n in enumerate(names)]
 writecsv(OUT/'jp_land_use.csv',summary)
 colors=np.array([[0]*4,[227,195,106,255],[45,125,92,255],[202,100,73,255],[76,159,210,255],[187,178,143,255]],dtype=np.uint8)
 script('landjp',dict(url=encoded(colors[grid]),bounds=[121,20,155,46],summary=summary))
 tiff('jp_land_use',grid,from_origin(121,46,1/80,1/120),0,'MLIT L03-a 2021 dominant class excluding sea and out-of-area. 1 farming, 2 forest, 3 developed, 4 inland waters, 5 other.')
def seismic():
 # Equidistant projection for regional buffer; rounded distances are not published.
 proj=Transformer.from_crs(4326,'+proj=aeqd +lat_0=36 +lon_0=138 +datum=WGS84 +units=m',always_xy=True)
 mask=sh.union_all([sh.make_valid(sh.transform(shape(f['geometry']),proj.transform,interleaved=False)) for f in json.loads((OUT/'jp_pref.geojson').read_bytes())['features']])
 sh.prepare(mask)
 allq=json.loads((ROOT/'seismic').read_bytes())['features']; fs=[]; stats=[]
 for f in allq:
  a=f['properties'];lon,lat,depth=f['geometry']['coordinates']
  date=datetime.fromtimestamp(a['time']/1000,timezone.utc)
  if not 2021<=date.year<=2025 or a['mag']<5 or lon<123:continue
  if not sh.dwithin(mask,sh.Point(*proj.transform(lon,lat)),100000):continue
  fs.append(dict(type='Feature',geometry=dict(type='Point',coordinates=[lon,lat]),properties=dict(id=f['id'],utc=date.isoformat(),year=date.year,depth_km=depth,magnitude=a['mag'],scale=a['magType'],url=a['url'])))
 for yr in range(2021,2026):
  mags=[x['properties']['magnitude'] for x in fs if x['properties']['year']==yr]
  stats.append(dict(year=yr,events=len(mags),m5=sum(m<6 for m in mags),m6=sum(6<=m<7 for m in mags),m7=sum(m>=7 for m in mags),maximum=max(mags)))
 print('USGS',len(fs),stats)
 assert len(set(f['properties']['id'] for f in fs))==len(fs)
 fc={'type':'FeatureCollection','features':fs}
 writecsv(OUT/'jp_seismic.csv',stats)
 jsonfile(OUT/'jp_seismic.geojson',fc)
 script('quakes',dict(geo=fc,annual=stats))
if __name__=='__main__':landcover();seismic()

