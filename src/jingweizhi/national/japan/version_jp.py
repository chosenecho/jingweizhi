from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import csv,sqlite3
from pathlib import Path

def build(output=None):
 base=Path(output) if output is not None else WORKSPACE_ROOT/'atlas'
 db=sqlite3.connect(base/'atlas.sqlite')
 def csvout(name,header,entries):
  with (base/name).open('w',encoding='utf-8-sig',newline='') as f:
   w=csv.writer(f);w.writerow(header);w.writerows(entries)
 csvout('jp_versions.csv',['指标','年度','单位','对照表','对照值','首选表','首选值','差额'],db.execute('select a.name,a.year,a.unit,a.source,a.value,b.source,b.value,round(b.value-a.value,6) from jp_value a join jp_current b using(name,year) where a.preferred=0 order by a.name,a.year,a.source'))
 csvout('jp_coverage.csv',['领域','指标','周期','单位','五年中有值年数','最新年份','完整五年'],db.execute('select domain,name,period,unit,sum(year between 2021 and 2025),max(year),sum(year between 2021 and 2025)=5 from jp_current group by domain,name order by domain,name'))
 csvout('jp_pref_sources.csv',['字段','来源','原表位置','说明'],[
  ['population2025','final','PDF 35','按地区日文名匹配总人口'],['over65pct2025','final','PDF 27','年龄构成采用不详补全值'],['area2026','01010','E11:E33 / K10:K33','按都道府县代码'],['cropsHa2024','08070','C11:C57','播种延面积'],['affected2024','29020','D10:D56','横线不强制转零'],['station/meanC/rainMM/sunHours','01100','B/D/V/R 11:57','1991–2020 年各代表站常值'],['geometry/code/zh/en','pref','iso_3166_2','边界经过简化'],['ja','02030','B12:B58','日本原名']])
 db.close()

if __name__ == '__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--output',type=Path,default=WORKSPACE_ROOT/'atlas')
 build(parser.parse_args().output)
