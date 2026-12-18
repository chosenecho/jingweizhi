"""Exercise AI maintenance using only the copied source bundle and an explicit base."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import manage


def read_json(path):return json.loads(path.read_bytes())
def write_json(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),'utf8')
def run(root,*args):
    subprocess.run([sys.executable,'-X','utf8',str(root/'manage.py'),*map(str,args)],cwd=root.parent,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','JING_OFFLINE':'1'},check=True)

def main(base):
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)/'source';manage.copy(manage.ROOT,root,manage.sources())
        # A temporary adopted indicator reuses known fixture observations in this isolated copy.
        candidates=root/'config/indicator-candidates.json';items=read_json(candidates)
        metric='TEST.HANDOFF';items.append([0,metric,'交接演练指标']);write_json(candidates,items)
        extra=root/'data/curated/strength-extra.json';values=read_json(extra)
        fixture=next(x for x in values if x['source']=='WDI').copy()
        fixture.update(id=metric,label='交接演练指标');values.append(fixture);write_json(extra,values)
        config=root/'config/indicators.json';indicators=read_json(config)
        domains=read_json(root/'config/domains.json');indicators[metric]=dict(domain=domains[0]['id'],topic=domains[0]['topics'][0],core=False);write_json(config,indicators)
        page=root/'web/guide/guide.html';page.write_text(page.read_text('utf8').replace('</body>','<!-- HANDOFF PAGE CHECK --></body>'),'utf8')
        lock=root/'config/releases/handoff.json';run(root,'lock-inputs','--output',lock)
        output=root/'dist/handoff';run(root,'integrate','--base',base,'--output',output,'--inputs',lock)
        data=json.loads((output/'strength-data.js').read_text('utf8').split('=',1)[1].rstrip(';'))
        assert metric in data['metrics'];assert data['metrics'][metric]['label']=='交接演练指标'
        assert any(x['id']==metric for x in data['audit'])
        assert '<!-- HANDOFF PAGE CHECK -->' in (output/'guide.html').read_text('utf8')
        assert set(data['metrics']) == set(indicators)
        # Restore modified inputs from the authoritative source list and check ordinary build parity.
        for relative in ['config/indicator-candidates.json','data/curated/strength-extra.json','config/indicators.json','web/guide/guide.html']:
            shutil.copyfile(manage.ROOT/relative,root/relative)
        restored=root/'dist/restored';run(root,'integrate','--base',base,'--output',restored)
        for file in base.iterdir():
            if file.is_file():assert file.read_bytes()==(restored/file.name).read_bytes(),file.name
        run(root,'check',restored)
        print(json.dumps(dict(indicator_addition=True,page_change=True,restored_byte_parity=True,isolated_check=True)))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--base',type=Path,required=True)
    main(parser.parse_args().base.resolve())
