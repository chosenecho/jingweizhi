import csv
import hashlib
import json
import tempfile
import unittest
import zipfile
import io
from pathlib import Path
from src.jingweizhi.sources import wpp_population_release as release

class WppPopulationReleaseTest(unittest.TestCase):
 def test_togo_update_matches_original_with_explicit_estimate_boundary(self):
  data=json.loads(release.INPUT.read_text(encoding='utf8'));meta=data['source'];archive=release.ROOT/meta['local_file'].split('!/')[0]
  with archive.open('rb') as f:self.assertEqual(hashlib.file_digest(f,'sha256').hexdigest(),meta['source_sha256'])
  with zipfile.ZipFile(archive) as z:expected=list(csv.DictReader(io.TextIOWrapper(z.open(meta['local_file'].split('!/',1)[1]),encoding='utf-8-sig')))
  self.assertEqual(len(data['observations']),len(expected))
  for got,want in zip(data['observations'],expected):
   for key in ['Time','LocID','ISO3_code','Location','Variant','VarID','PopTotal','PopMale','PopFemale']:
    self.assertEqual(got[key],want[key])
  with tempfile.TemporaryDirectory() as tmp:
   self.assertEqual(release.build(tmp),151)
   with (Path(tmp)/release.OUTPUT).open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
   self.assertEqual(len(rows),151);self.assertEqual(rows[0]['statistical_status'],'estimate');self.assertEqual(rows[73]['year'],'2023');self.assertEqual(rows[73]['statistical_status'],'estimate');self.assertEqual(rows[74]['statistical_status'],'medium_projection');self.assertTrue(all(r['license']=='CC BY 3.0 IGO' and r['unit']=='thousands of persons' for r in rows))
   data['observations'][0]['LocID']='156';bad=Path(tmp)/'bad.json';bad.write_text(json.dumps(data),encoding='utf8')
   with self.assertRaises(ValueError):release.build(tmp,bad)

if __name__=='__main__':unittest.main()
