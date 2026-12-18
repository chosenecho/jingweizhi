"""Build a searchable, positive-listed offline data library and SHA-256 manifest."""
from src.jingweizhi.common.paths import ROOT as PROJECT_ROOT
from pathlib import Path
from collections import Counter
import hashlib,sqlite3,json,re,csv,shutil
from src.jingweizhi.pipeline.audit import data,db_read,sha,OUT
SCRIPTS="""remote-sensing-summary directory-index directory-summary directory-data remote-sensing-data strength-data strength-index monthly-data district-shapes district-data aliases area-network census-pref climate commercial d3 elevation flow-data highways japan-data lakes landjp layer-index models motor municipal nations physical place-labels popjp production profiles quakes rail-history rail2021 rail2022 rail2023 rail2024 rail2025 railroads recovery regional-data rivers road-pref roads slopejp three topojp trade world""".split()
TITLES="""
remote-sensing-estimates.csv|跨国|遥感水体候选估计及方法限制
remote-sensing-scenes.csv|跨国|Sentinel-2候选场景、观测时间及范围口径
directory-records.csv|跨国|设施与组织批量目录及来源版本
directory-coverage.csv|跨国|各实体分类收录数量与缺口
strength-audit.csv|跨国|八领域关键指标覆盖与待补充清单
atlas.sqlite|数据库|基础研究库 · SQLite
resilience.gpkg|地理|全部矢量图层 · GeoPackage
district.csv|地区|世界地区 · 名称、制图面积与交通线
district_estimate.csv|地区|分区人口模型估计与有值像元数
district_coverage.csv|地区|格网覆盖、未分配和分区匹配率
district_source.csv|地区|地区统计表与格网来源
official_region.csv|地区|官方分区人口与参考时点
subregion_links.csv|地区|官方记录到制图单元的对应关系
us_components.csv|地区|美国各州人口自然变动与迁移分量
spatial_catalog.csv|地理|图层名、几何类型、要素数与字段
area_network.csv|地理|按地区裁切的底图线段及其图面长度
world_elevation.tif|地理|全球陆地高程 · ETOPO
jp_land_use.tif|地理|日本土地利用主要类别
jp_population_grid.tif|地理|日本人口空间估计 · WorldPop
jp_slope.tif|地理|日本坡度
jp_terrain.tif|地理|日本地形高程
entities.csv|跨国|实体目录、当地名、地区与收入组
alias.csv|跨国|名称别名与代码
international.csv|跨国|逐国指标值、单位、出处与脚注
metadata.csv|跨国|指标定义、提供机构、版本与许可
coverage.csv|跨国|各地区每项指标的有值年份和最新值
indicator_audit.csv|跨国|指标候选及纳入和排除原因
national_detail.csv|专题|各国逐期观测与原表定位
national_profile.csv|专题|各国专题覆盖与校验码
national_source.csv|专题|各国原始出处、网址和使用条件
national_case.csv|专题|危机与恢复案例
national_section.csv|专题|15 个领域的结论、局限和来源
national_series.csv|专题|各国序列名称、单位与口径
assessment.csv|评价|两套模型的结果、范围和敏感性
assessment_factor.csv|评价|分项数值、权重和计算过程
models.json|评价|模型定义与阈值
jp_month_detail.csv|日本|日本月度观测与多次发布版本
jp_month_source.csv|日本|日本月报与快报原件和校验码
jp_month_metric.csv|日本|月度指标名称、单位与样本说明
jp_values.csv|日本|日本全国原表值与重叠版本
jp_versions.csv|日本|重叠版本差额
jp_source.csv|日本|日本资料来源与许可
jp_sources.json|日本|日本来源字典
jp_coverage.csv|日本|日本全国逐项五年覆盖
jp_airports.csv|日本|民航机场年度统计
jp_boundary_qa.json|日本|地方边界与统计表连接检查
jp_cases.json|日本|历史事件与恢复证据
jp_climate.csv|日本|代表站年度气候
jp_evacuation.csv|日本|灾后疏散与安置
jp_food_balance.csv|日本|食物供需平衡与自给率
jp_historical_codes.csv|日本|历史行政区划名称与现行代码
jp_land_use.csv|日本|土地利用类别面积
jp_manufacturing.csv|日本|制造业分行业统计
jp_motor_pref.csv|日本|都道府县汽车运输
jp_motor_total.csv|日本|全国汽车运输
jp_municipal.csv|日本|市区町村人口、年龄与家庭
jp_noto_rehousing.csv|日本|能登安置与住房恢复
jp_physical.csv|日本|地形与土地统计
jp_ports.csv|日本|港口年度货运
jp_pref.csv|日本|都道府县概览
jp_pref_sources.csv|日本|都道府县逐字段出处
jp_rail_operators.csv|日本|铁路运营单位与路网图形统计
jp_rail_summary.csv|日本|历年铁路记录汇总
jp_regional_dictionary.csv|日本|地区指标词典与原表列
jp_regional_values.csv|日本|地方统计明细与原表单元格
jp_roads_by_pref.csv|日本|分区道路统计
jp_seismic.csv|日本|区域历史地震目录
jp_station_changes.csv|日本|年度车站图层差异
jp_station_locality.csv|日本|车站与普查行政区匹配
jp_trade_goods.csv|日本|贸易分商品统计
jp_trade_monthly.csv|日本|月度贸易
jp_trade_partners.csv|日本|分伙伴贸易
jp_truck_goods.csv|日本|货车运输品类与周转量
sources.json|版本|输入文件与公开来源指纹
inputs.csv|版本|输入原件校验码及采集时间
snapshot.json|版本|版本、表行数与图层指纹
changes.csv|版本|相邻版本观测变动与精度差异
schema.csv|版本|SQLite 数据表、字段、类型和主键
"""
GEO={
 'districts':'全球次国家分区与格网估计',
 'railroads':'世界铁路概览','roads':'世界公路概览','world':'世界分区边界',
 'jp':'日本铁路 2025','jp_highways':'日本高速公路 2025','jp_municipal':'日本普查行政区',
 'jp_pref':'日本都道府县','jp_geo-hydro':'日本主要河流','jp_lakes':'日本湖泊','jp_seismic':'日本历史地震',
 'country_map':'分区边界与五年指标','road_by_area':'按地区分割的公路图线','rail_by_area':'按地区分割的铁路图线',
 **{'jp'+str(y):'日本铁路 '+str(y) for y in range(2021,2025)},
 **{'stations'+str(y):'日本车站记录 '+str(y) for y in range(2021,2026)}}
def downloads(ids):
 rows=[s.split('|') for s in TITLES.strip().splitlines()]
 rows.extend([k+'.geojson','地理',title] for k,title in GEO.items())
 rows.extend(['profile-'+i+'.json','专题',v['title']+' · 本国专题与出处'] for i,v in ids.items())
 rows.extend([k+'-LICENSE.txt','许可',k+' 许可文本'] for k in ('D3','THREE','BABEL','UNICODE'))
 return rows
def directory_hosts():
 from src.jingweizhi.common.paths import ROOT
 from src.jingweizhi.sources.official import extend
 d=json.loads((ROOT/'data/curated/directory-source.json').read_bytes())
 adopted=json.loads((ROOT/'data/curated/official-directory.json').read_bytes())
 return sorted({r['host'] for r in d['records']+adopted['records']})
def data_files(ids,root=None):
 if not isinstance(ids,dict):ids={i:{'title':i} for i in ids}
 result={'directory-country-'+i+'.js' for i in directory_hosts()}|{r[0] for r in downloads(ids)}|{s+'.js' for s in SCRIPTS}|{'profile-'+i+'.js' for i in ids}|{'library-data.js','LICENSE'}
 if root is not None and (Path(root)/'pilot-ember-monthly.csv').is_file():result.add('pilot-ember-monthly.csv')
 if root is not None and (Path(root)/'pilot-unctad-ict-trade.csv').is_file():result.add('pilot-unctad-ict-trade.csv')
 if root is not None and (Path(root)/'pilot-wpp-togo-population.csv').is_file():result.add('pilot-wpp-togo-population.csv')
 for name in ('pilot-wdi-gdp-consumption.csv','pilot-cropland.csv','pilot-ember-yearly.csv'):
  if root is not None and (Path(root)/name).is_file():result.add(name)
 if root is not None and (Path(root)/'map-platform-index.js').is_file():
  from ..geography.map_platform import files
  result.update(files(root))
 return result
def web_files():
 from ..common.assets import web_sources
 return set(web_sources())
def manifest(root,files):
 with (root/'SHA256SUMS.txt').open('w',encoding='utf8',newline='\n') as f:
  for name in sorted(files):
   f.write(sha(root/name)+'  '+name+'\n')
def make(root=None):
 OUT=Path(root) if root is not None else globals()["OUT"]
 shutil.copyfile(PROJECT_ROOT/'LICENSE',OUT/'LICENSE')
 d=db_read(OUT/'atlas.sqlite');d.row_factory=sqlite3.Row
 snapshot=json.loads((OUT/'snapshot.json').read_bytes())
 ids={k:dict(title=title) for k,title in d.execute('select entity,title from national_profile order by entity')}
 with (OUT/'schema.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['relation','type','rows','column','declared_type','primary_key_order','not_null'])
  for name,typ in d.execute("select name,type from sqlite_master where type in ('table','view') and name not like 'sqlite_%' order by name"):
   for i,col,dtype,required,default,pk in d.execute('pragma table_info("'+name+'")'):
    w.writerow([name,typ,snapshot['tables'][name],col,dtype,pk,required])
 sources={(s['entity'],s['id']):dict(s) for s in d.execute('select * from national_source')}
 cases=[dict(entity=i,name=k,date=t,text=v,limit=u,sources=[sources[(i,l)] for l in json.loads(keys)]) for i,k,t,v,u,keys in d.execute('select * from national_case order by entity,name')]
 rejects=[list(r) for r in d.execute('select * from indicator_audit') if r[6]!='收录']
 entries=downloads(ids)
 if (OUT/'pilot-ember-monthly.csv').is_file():entries.append(['pilot-ember-monthly.csv','跨国','法国月度发电量试点 · Ember'])
 if (OUT/'pilot-unctad-ict-trade.csv').is_file():entries.append(['pilot-unctad-ict-trade.csv','跨国','法国 ICT 商品贸易试点 · UNCTADstat'])
 if (OUT/'pilot-wpp-togo-population.csv').is_file():entries.append(['pilot-wpp-togo-population.csv','跨国','多哥总人口估计与预测 · UN WPP 2024'])
 for name,title in [('pilot-wdi-gdp-consumption.csv','不变价 GDP 与居民消费占比 · WDI'),('pilot-cropland.csv','2024 年永久作物用地占比 · WDI'),('pilot-ember-yearly.csv','年度总发电量 · Ember')]:
  if (OUT/name).is_file():entries.append([name,'跨国',title])
 summary=[dict(file=name,type=category,title=label,bytes=(OUT/name).stat().st_size,sha256=sha(OUT/name)) for name,category,label in entries]
 result=dict(files=summary,summary=snapshot,cases=cases,exclusions=rejects)
 (OUT/'library-data.js').write_text('const LIBRARY='+data(result)+';',encoding='utf8')
 manifest(OUT,web_files()|data_files(ids,OUT))
 print('Library',len(summary),'downloads,',len(cases),'cases,',len(web_files()|data_files(ids,OUT)),'static files')
 d.close()
if __name__=='__main__':make()
