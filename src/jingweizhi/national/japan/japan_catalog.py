"""Source registry for tables and map derivatives, including attribution notices."""
from src.jingweizhi.national.japan.supplement import *
def catalogue(S):
 gov='政府公开统计，按原表署名。由经纬志加工。'
 mlit='日本国土交通省'; stat='日本总务省统计局'
 cc='CC BY 4.0 · 署名原提供者，经纬志对数据做了筛选、坐标转换、概化或重分类。'
 for k,title in [
  ('pop25.xlsx','国势调查 2025 · 人口等基本集计 表1'),
  ('did25.xlsx','国势调查 2025 · 人口集中地区'),
  ('age25.xlsx','国势调查 2025 · 按年龄与性别分组')]:register(S,k,title,stat)
 for i in range(1,13):
  if i<=10:register(S,f'city{i}.xlsx','统计看市区町村 · 2026 年版 第'+str(i)+'表',stat)
  register(S,f'pref{i}.xlsx','统计看都道府县 · 2026 年版 第'+str(i)+'表',stat)
 register(S,'airports.xlsx','空港管理状況調書 · 令和7年 航空旅客・貨物等',mlit)
 for y in range(2020,2025):
  for i in range(3):
   register(S,f'p{y}-{i}.xlsx','港湾統計年報 '+str(y)+' · '+['全国总表','甲种港湾','乙种港湾'][i],mlit)
 register(S,'n06.zip','国土数值信息 N06 · 2025 年高速道路现状',mlit,cc+' 仅使用本年度现状，不制作时序。')
 register(S,'wpjpn.tif','Global2 R2025A · Japan 2025 · UN-adjusted constrained · 30″','WorldPop / University of Southampton',cc+' 独立的模型估计栅格，数据页列明的底层数据条件继续适用。')
 register(S,'etopo.tif','ETOPO 2022 60″ · surface elevation · DOI 10.25921/fd45-gt74','NOAA NCEI','美国政府公开数据 · 由经纬志重采样、裁剪及计算坡度。')
 for k in ['geo-hydro','lakes']:
  register(S,k,'Natural Earth 1:10m · '+k,'Natural Earth','公有领域 · 按概化边界裁剪。')
 register(S,'seismic','USGS ComCat 地震目录 · 2021–2025，区域筛选后 M≥5','USGS Earthquake Hazards Program','美国政府公开数据 · 仅历史目录，标明事件 ID 及原始链接。')
 for k in ['landlist','n06list','adminlist']:
  register(S,k,{'landlist':'L03-a 2021 土地利用三次网格','n06list':'N06 2025 高速道路使用说明','adminlist':'N03 2026 行政区域使用说明'}[k],mlit,cc+(' 仅当年现状。' if k=='n06list' else ''))
 for i in range(1,48): register(S,f'n03-{i:02}.zip',f'N03 行政区域 2026-01-01 · 地区 {i:02}',mlit,cc)
 for f in sorted(ROOT.glob('land????.zip')):register(S,f.name,'L03-a 2021 土地利用网格 · '+f.stem[4:],mlit,cc)

