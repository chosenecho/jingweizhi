import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
import duckdb
from src.jingweizhi.sources import unctad_trade_release as release

class UnctadTradeReleaseTest(unittest.TestCase):
 def test_exactly_matches_raw_table_and_rejects_scope_changes(self):
  data=json.loads(release.INPUT.read_text(encoding='utf8'));meta=data['source']
  root=release.ROOT
  archive=root/'research/domain-collect'/meta['source_file'].split('!/')[0]
  with archive.open('rb') as f:self.assertEqual(hashlib.file_digest(f,'sha256').hexdigest(),meta['source_sha256'])
  db=duckdb.connect(str(root/'evidence/sources/grokbot-domain-20261216/data.duckdb'),read_only=True)
  expected=db.sql('''select Year,Economy,"Economy Label",Partner,"Partner Label",Flow,"Flow Label",IctGoodsCategory,"IctGoodsCategory Label","Millions of US$ at current prices","Millions of US$ at current prices Footnote","Millions of US$ at current prices Missing value" from raw_e0cab95c6e9ad398900a39bc where Economy='250' and Partner='0000' and Year between '2020' and '2022' order by Year,Flow,IctGoodsCategory''').fetchall()
  actual=[(r['year'],r['reporter'],r['reporter_label'],r['partner'],r['partner_label'],r['flow'],r['flow_label'],r['category'],r['category_label'],r['value_million_current_usd'],r['value_footnote'],r['value_missing']) for r in data['observations']]
  self.assertEqual(actual,expected);self.assertEqual(len(actual),36)
  db.close()
  with tempfile.TemporaryDirectory() as tmp:
   self.assertEqual(release.build(tmp),36)
   with (Path(tmp)/release.OUTPUT).open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
   self.assertEqual(len(rows),36);self.assertTrue(all(x['license']=='CC BY 3.0 IGO' for x in rows))
   data['observations'][0]['reporter']='156';bad=Path(tmp)/'bad.json';bad.write_text(json.dumps(data),encoding='utf8')
   with self.assertRaises(ValueError):release.build(tmp,bad)

if __name__=='__main__':unittest.main()
