import csv,hashlib,json,tempfile,unittest,copy
from pathlib import Path
from manage import enrolled
from src.jingweizhi.indicators.build import COUNTRIES
from src.jingweizhi.sources import ember_yearly_release as module

class EmberYearlyTest(unittest.TestCase):
 def test_all_values_and_export(self):
  data=json.loads(module.INPUT.read_text(encoding='utf8'));p=module.ROOT/data['source']['local_file']
  with p.open('rb') as f:self.assertEqual(hashlib.file_digest(f,'sha256').hexdigest(),data['source']['sha256'])
  expected={}
  with p.open(encoding='utf-8-sig',newline='') as f:
   for r in csv.DictReader(f):
    if r['ISO 3 code'] in COUNTRIES and r['Area type']=='Country or economy' and r['Electricity source']=='Total generation' and r['Is aggregated source']=='True' and r['Generation (TWh)']:
     key=(r['ISO 3 code'],r['Year']);self.assertNotIn(key,expected);expected[key]=r['Generation (TWh)']
  self.assertEqual(len(expected),5267)
  self.assertEqual({(r['entity'],r['year']):r['value'] for r in data['observations']},expected)
  self.assertEqual(set(data['entities']),COUNTRIES)
  self.assertEqual(set(data['missing_entities']),COUNTRIES-{e for e,y in expected})
  self.assertEqual(set(enrolled())-{e for e,y in expected},set())
  with tempfile.TemporaryDirectory() as tmp:
   self.assertEqual(module.build(tmp),len(expected))
   with (Path(tmp)/module.OUTPUT).open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
   self.assertEqual({(r['entity'],r['year']):r['value'] for r in rows},expected)
   self.assertEqual(len(rows),len(expected))
   self.assertTrue(all(r['aggregated']=='True' and r['area_type']=='Country or economy' and r['license']=='CC BY 4.0' and r['source_sha256']==data['source']['sha256'] for r in rows))
 def test_reject_mutations(self):
  original=json.loads(module.INPUT.read_text(encoding='utf8'))
  changes=[('entity','CHN'),('year','2026'),('value','NaN'),('value','-1'),('value',''),('unit','GWh'),('aggregated','False'),('area_type','Region'),('electricity_source','Demand')]
  with tempfile.TemporaryDirectory() as tmp:
   for key,value in changes:
    data=copy.deepcopy(original);data['observations'][0][key]=value
    p=Path(tmp)/'bad.json';p.write_text(json.dumps(data),encoding='utf8')
    with self.subTest(key=key,value=value),self.assertRaises(ValueError):module.build(tmp,p)
   for mutation in ['duplicate','metadata','removed','scope']:
    data=copy.deepcopy(original)
    if mutation=='duplicate':data['observations'].append(data['observations'][0]);data['observation_count']+=1
    if mutation=='metadata':data['source']['terms_url']='https://example.com'
    if mutation=='removed':data['observations'].pop()
    if mutation=='scope':data['entities'].append('CHN')
    p=Path(tmp)/'bad.json';p.write_text(json.dumps(data),encoding='utf8')
    with self.subTest(mutation=mutation),self.assertRaises(ValueError):module.build(tmp,p)

if __name__=='__main__':unittest.main()
