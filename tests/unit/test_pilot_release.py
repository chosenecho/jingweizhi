import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from src.jingweizhi.sources import pilot_release

class PilotReleaseTest(unittest.TestCase):
 def test_export_against_original_and_reject_bad_data(self):
  data=json.loads(pilot_release.INPUT.read_text(encoding='utf8'))
  original=pilot_release.ROOT/data['source']['local_file']
  with original.open('rb') as f:self.assertEqual(hashlib.file_digest(f,'sha256').hexdigest(),data['source']['sha256'])
  with original.open(encoding='utf-8-sig',newline='') as f:
   expected={r['Date']:r['Generation (TWh)'] for r in csv.DictReader(f) if r['ISO 3 code']=='FRA' and r['Electricity source']=='Total generation' and r['Date'][:4] in ('2020','2021','2022')}
  self.assertEqual({r['date']:r['value'] for r in data['observations']},expected)
  with tempfile.TemporaryDirectory() as tmp:
   self.assertEqual(pilot_release.build(tmp),36)
   with (Path(tmp)/pilot_release.OUTPUT).open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
   self.assertEqual({r['date']:r['value'] for r in rows},expected)
   self.assertTrue(all(r['license']=='CC BY 4.0' and r['source_sha256']==data['source']['sha256'] for r in rows))
   data['observations'][0]['entity']='CHN'
   bad=Path(tmp)/'bad.json';bad.write_text(json.dumps(data),encoding='utf8')
   with self.assertRaises(ValueError):pilot_release.build(tmp,bad)

if __name__=='__main__':unittest.main()
