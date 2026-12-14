"""Prepare a Pages upload while retaining original URLs for large files."""
import argparse,hashlib,json,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False);files={}
for f in a.source.iterdir():
 if not f.is_file():continue
 if f.stat().st_size<=25*1024**2:shutil.copyfile(f,a.output/f.name);continue
 parts=[];(a.output/'_chunks').mkdir(exist_ok=True)
 with f.open('rb') as stream:
  while block:=stream.read(8*1024**2):
   h=hashlib.sha256(block).hexdigest();(a.output/'_chunks'/h).write_bytes(block);parts.append('/_chunks/'+h)
 files['/'+f.name]={'size':f.stat().st_size,'parts':parts}
base=Path(__file__).resolve().parent
worker=(base/'pages-worker.js').read_text('utf8');worker='const files='+json.dumps(files,separators=(',',':'))+';'+worker.split(';',1)[1]
(a.output/'_worker.js').write_text(worker,encoding='utf8')
(a.output/'_routes.json').write_text(json.dumps({'version':1,'include':list(files),'exclude':[]}),encoding='utf8')
shutil.copyfile(base/'pages-headers.txt',a.output/'_headers')
print('Prepared',a.output,'with',len(files),'large files reconstructed at original paths')
