"""Geospatial rendering assets made from numerical elevation and population grids."""
from src.jingweizhi.geography.regions import *
import rasterio as rio,numpy as np
from rasterio.features import rasterize
from rasterio.transform import from_bounds
from rasterio.windows import Window
from rasterio.enums import Resampling
from scipy.ndimage import gaussian_filter
from PIL import Image
import base64,io,math
def encoded(grid):
 buf=io.BytesIO()
 Image.fromarray(grid).save(buf,format='PNG')
 return 'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()
def script(name,values):
 (OUT/(name+'.js')).write_text('const '+name.upper()+'='+dump(values)+';',encoding='utf8')
def tiff(name,data,tf,missing,desc):
 with rio.open(OUT/(name+'.tif'),'w',driver='GTiff',count=1,tiled=True,width=data.shape[1],height=data.shape[0],crs='EPSG:4326',transform=tf,dtype=data.dtype,nodata=missing,compress='deflate') as dst:
  dst.write(data,1);dst.set_band_description(1,desc)
def topography():
 world=json.loads((OUT/'world.geojson').read_bytes())['features']
 height,width=1440,2880
 tf=from_bounds(-180,-90,180,90,width,height)
 land=rasterize((f['geometry'] for f in world),out_shape=(height,width),transform=tf).astype(bool)
 with rio.open(ROOT/'etopo.tif') as ds:
  assert ds.width==21600 and ds.height==10800
  z=ds.read(1,out_shape=(height,width),resampling=Resampling.average,out_dtype='float32')
  # heights above sea level; values at offshore cells removed.
  zz=np.maximum(0,z);zz[~land]=0
  grid=np.round(np.minimum(zz/35,255)).astype('uint8')
  # single-byte normalized height sent as PNG; green channel is relief lighting
  y,x=np.gradient(gaussian_filter(zz,.62))
  light=np.clip(142+(y-x)*.18,36,248)
  script('elevation',{'url':encoded(np.dstack([grid,light.astype('uint8'),land.astype('uint8')*255])),'step':35})
  tiff('world_elevation',np.where(land,z,-32768).round().astype('int16'),tf,-32768,'ETOPO 2022 / altitude (m) aggregated to 7.5 arc minutes. Land mask Natural Earth.')
  extent=[122,20,155,46];w=1980;h=1560
  z=ds.read(1,window=Window(18120,2640,w,h),out_dtype='float32')
  tf=from_bounds(*extent,w,h)
  shapes=[f['geometry'] for f in json.loads((OUT/'jp_municipal.geojson').read_bytes())['features']]
  mask=rasterize(shapes,out_shape=(h,w),transform=tf).astype(bool)
  tiff('jp_terrain',np.where(mask,z,-32768).astype('int16'),tf,-32768,'Japan / ETOPO 2022 60 arc seconds - height in metres, EGM2008')
  # light from upper left with attenuation in higher terrain, colour ramps by elevation
  y,x=np.gradient(gaussian_filter(z,.68))
  light=np.clip(1+(y-x)*.00105,.56,1.29)
  rgb=np.array([[197,224,189],[143,196,156],[88,155,124],[137,143,99],[190,164,113],[169,129,107],[239,230,208],[255,255,252]])
  levels=[0,80,300,650,1000,1600,2300,3300]
  colors=np.dstack([np.clip(np.interp(z,levels,row)*light,0,255).astype('uint8') for row in rgb.T]+[mask.astype('uint8')*255])
  script('topojp',dict(url=encoded(colors),bounds=extent))
  # degree distances adjusted by latitude; slope is a regional approximation
  yy,xx=np.gradient(z)
  distance=111195/60
  slope=np.degrees(np.arctan(np.hypot(yy/distance,xx/(distance*np.cos(np.radians(46-(np.arange(h)+.5)/60))[:,None]))))
  tiff('jp_slope',np.where(mask,slope,-9999).astype('float32'),tf,-9999,'Approximate slope in degrees at 60 arc seconds')
  colors=np.dstack([np.interp(slope,[0,2,6,12,18,27],row).astype('uint8') for row in np.array([[233,230,207],[212,218,169],[176,194,134],[209,165,94],[174,94,60],[101,45,53]]).T]+[mask.astype('uint8')*255])
  script('slopejp',dict(url=encoded(colors),bounds=extent))
 with rio.open(ROOT/'wpjpn.tif') as ds:
  # Modelled people per cell. Preserve nodata; no rescaling to census count.
  p=ds.read(1); tf=ds.transform
  mask=(p>0)
  print('WorldPop raster',p[mask].sum(dtype='float64'),p[mask].max())
  levels=[0,10,100,500,1500,5000,10000,25000]
  colors=np.dstack([np.interp(p,levels,row).astype('uint8') for row in np.array([[238,239,217],[210,220,173],[162,199,161],[95,166,150],[39,116,121],[23,75,106],[57,43,102],[86,29,67]]).T]+[mask.astype('uint8')*255])
  script('popjp',dict(url=encoded(colors),bounds=list(ds.bounds)))
  tiff('jp_population_grid',p,tf,ds.nodata,'WorldPop R2025A 2025 constrained UN adjusted, estimated persons per 30 arc second cell')
def water():
 pref=json.loads((OUT/'jp_pref.geojson').read_bytes())['features']
 mask=sh.union_all([sh.make_valid(shape(f['geometry'])) for f in pref]).buffer(.025)
 sh.prepare(mask)
 for k in ['geo-hydro','lakes']:
  items=[]
  for f in json.loads((ROOT/k).read_bytes())['features']:
   a=f['properties'];g=shape(f['geometry'])
   if not sh.intersects(mask,g):continue
   g=sh.make_valid(g).intersection(mask)
   if g.is_empty:continue
   items.append(dict(type='Feature',geometry=mapping(sh.set_precision(g,.00001)),properties={'name':a.get('name_ja') or a.get('name') or '','kind':a.get('featurecla')}))
  print(k,len(items))
  fc=dict(type='FeatureCollection',features=items)
  jsonfile(OUT/('jp_'+k+'.geojson'),fc)
  script('rivers' if k=='geo-hydro' else 'lakes',fc)
if __name__=='__main__':
 with rio.Env(GDAL_CACHEMAX=128*1024*1024):topography()
 water()

