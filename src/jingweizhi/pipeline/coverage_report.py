"""Generate a release-specific, human-readable coverage inventory from the verified database."""
from src.jingweizhi.pipeline.audit import db_read,sha
from pathlib import Path
import json,collections,re
def clean(s):
 return re.sub(r'\s+',' ',str(s)).strip().replace('|','\\|').replace('<','&lt;').replace('>','&gt;')
def coverage(site,target):
 d=db_read(site/'atlas.sqlite')
 m=json.loads((site/'snapshot.json').read_bytes())
 assert sha(site/'atlas.sqlite')==m['sha256']
 def one(q,*args):return d.execute(q,args).fetchone()[0]
 def count(table):return m['tables'][table]
 sections=[f"# 数据覆盖与阅读索引 · {m['edition']}",'']
 add=sections.append
 def table(heads,rows):
  sections.extend(['| '+' | '.join(heads)+' |','|'+'---|'*len(heads)])
  for row in rows:add('| '+' | '.join(clean(k) for k in row)+' |')
  add('')
 add(f"本版纳入 **{count('national_profile')} 个本国专题**。各有十五节，合计 {count('national_series'):,} 个专题指标、{count('national_value'):,} 条逐年观测、{count('national_case'):,} 个历史案例。{m['national_full']:,} 个专题指标在 2021 至 2025 年每年都有值。2026 年列含 {m['national_latest']:,} 条记录，具体时段与数据状态见原表。")
 add('')
 add(f"世界名录含 {count('entity')} 个条目，其中 {m['map_units']} 个可在世界概览中绘制，{m['statistical_units']} 个有单列跨国年度统计。跨国比较使用 {count('metric')} 项指标、{count('observation'):,} 条观测。各统计区和属地按来源单列。")
 add('')
 add('## 一览')
 add('')
 add('“有数值的领域”统计至少有一个指标的章节。领域内可能另有定性研究、来源及局限说明。2026 年列含年内数据、预算、预测和计划等，不能据此计算全年同比。来源数按本国来源编号计，不同专题会重复引用同一文件。')
 add('')
 ss=list(d.execute("""select a.entity,a.title,a.series_count,a.full_5y,a.observations,a.sources,a.case_count,a.lead,
 (select count(distinct domain) from national_series s where s.entity=a.entity),
 (select count(*) from national_value v where v.entity=a.entity and year=2026),
 (select count(sha256) from national_source x where x.entity=a.entity)
 from national_profile a order by case entity when 'JPN' then 0 when 'USA' then 1 when 'KOR' then 2 when 'PHL' then 3 when 'ISR' then 4 else 5 end, entity"""))
 table(['代码','专题','有数值的领域','指标','五年有值','逐年记录','2026 年列','附原件哈希的来源 / 来源数','案例'],
 [(i,k,dom,n,full,obs,latest,f'{hashed} / {src}',cases) for i,k,n,full,obs,src,cases,_,dom,latest,hashed in ss])
 add('## 资料层级')
 add('')
 add('各层会引用相同来源或派生统计，行数不能直接相加当作独立证据量。')
 add('')
 table(['研究层','覆盖','使用时注意'],[
 ('跨国年度观测',' · '.join(f'{y} 年 {n:,}' for y,n in m['global_by_year'].items()),'底层为国际机构的同口径序列，近年缺数较多'),
 ('日本全国年度',f"{count('jp_current'):,} 条首选记录，含对照版 {count('jp_value'):,} 条",'专题总数已计算首选记录'),
 ('日本月度',f"{count('jp_month_metric')} 项，{one('select sum(preferred) from jp_month'):,} 条首选记录，含版本 {count('jp_month'):,} 条",'不并入年度指标，分别显示月报、快报和汇编'),
 ('日本地方',f"{count('jp_pref')} 个都道府县、{count('jp_municipal'):,} 个普查单元，{count('jp_regional_values'):,} 个来源单元格",'地方变量有多种参考年和单位，含缺值标记'),
 ('地区人口估算',f"{one('select count(distinct entity) from district_coverage')} 个国家或地区，{count('district_estimate'):,} 个分区年度值",'正值像元中心汇总，未匹配人口另列'),
 ('官方分区统计',f"{count('official_region'):,} 条",'含不同统计时点，组合行政区只计一次'),
 ('公共 GIS 图层',f"{len(m['layers'])} 个矢量图层，共 {sum(x['rows'] for x in m['layers'].values()):,} 个要素记录",'含多年份和派生裁切图层，不能当作设施数量'),
 ('输入锁定清单',f"{m['inputs']:,} 份原件回执",'另有专题自带记录及人工查证项，两者有交集')])
 add('## 跨国评价可算范围')
 add('')
 table(['模型','年度','有全套输入的条目','未给出总分'],[(dict(services='公共服务覆盖',civil='民生与发展能力')[method],y,n,z-n) for method,y,n,z in d.execute('select model,year,count(score),count(*) from assessment group by model,year order by model,year')])
 add('## 各国从哪里读起')
 add('')
 add('在“国家档案”中输入三字代码后选择本国专题。下列为专题导读。证据、时间和单位请对照各章节来源及 national_detail.csv。每个专题内的来源编号独立，跨国合并需同时保留实体代码。')
 add('')
 for i,k,n,full,obs,src,cases,lead,dom,latest,hashed in ss:
  add('### '+k+' · '+i);add('');add(clean(lead));add('')
  gaps=[str(j) for j, in d.execute("select domain from national_section a where entity=? and not exists(select 1 from national_series b where b.domain=a.domain and b.entity=a.entity) order by domain",(i,))]
  if gaps:
   add('仅有文字与出处的领域编号为 '+ '、'.join(gaps)+'。');add('')
  if latest:
   kinds=[f'{kind}（{x}）' for kind,x in d.execute("select kind,count(*) as n from national_value where entity=? and year=2026 group by kind order by n desc,kind",(i,))]
   add('2026 年列的主要标记为 '+clean('、'.join(kinds[:4]))+(' 等。' if len(kinds)>4 else '。'));add('')
 add('---');add('');add('本索引从已校验的 SQLite 研究库生成，数据库 SHA-256 为 `'+m['sha256']+'`。')
 target.write_text('\n'.join(sections)+'\n',encoding='utf8');d.close()

