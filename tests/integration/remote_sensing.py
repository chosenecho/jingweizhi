"""Metadata/derived-data checks, with optional local pixel recomputation."""
import argparse,json,hashlib
from pathlib import Path
from src.jingweizhi.remote_sensing.build import build
import tempfile

def run(pixels=False):
 root=Path('research/remote_sensing')
 with tempfile.TemporaryDirectory() as td:
  d=build(td);assert len(d['records'])==134 and len({r['item_id'] for r in d['records']})==134
  assert {r['category'] for r in d['records']}=={'机场','港口','能源设施'}
  assert {t['id'] for t in d['targets']}=={r['id'] for r in d['records']}
  assert len(d['targets'])==18 and len(d['estimates'])==4
  p=d['estimates'][0];r=p['result']
  assert r['water_candidate_pct']==round(r['water_candidate_pixels']/r['valid_pixels']*100,3)
  assert r['threshold_sensitivity_pct']['-0.1']>=r['water_candidate_pct']>=r['threshold_sensitivity_pct']['0.1']
  if pixels:
   from src.jingweizhi.remote_sensing.remote_sensing_measure import calculate
   path=root/p['pixel_file'];assert hashlib.sha256(path.read_bytes()).hexdigest()==p['pixel_sha256']
   assert calculate(path)==r
 from src.jingweizhi.remote_sensing.remote_sensing_batch import verify as verify_batch
 verify_batch()
 print('Remote sensing metadata, arithmetic and '+('pixel recomputation' if pixels else 'offline data')+' passed')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--pixels',action='store_true');run(p.parse_args().pixels)
