"""Validate explicit execution, archive records and frontend dependency declarations."""
import ast,json,unittest
from pathlib import Path
from src.jingweizhi.common.paths import ROOT
from src.jingweizhi.common.assets import web_sources

class CompletionTests(unittest.TestCase):
    def test_procedural_scripts_have_explicit_entry(self):
        for relative,name in [('geography/build.py','build'),('national/japan/japan.py','build'),('national/japan/version_jp.py','build'),('sources/extract_eia.py','main'),('sources/extract_ember.py','main')]:
            tree=ast.parse((ROOT/'src/jingweizhi'/relative).read_text('utf8'))
            self.assertTrue(any(isinstance(n,ast.FunctionDef) and n.name==name for n in tree.body))
            for n in tree.body:
                self.assertNotIsInstance(n,(ast.For,ast.With,ast.Try,ast.While),relative)

    def test_frontend_contract(self):
        import re
        assets=web_sources()
        contract=json.loads((ROOT/'docs/frontend-contracts.json').read_bytes())['pages']
        self.assertEqual(set(contract),{n for n in assets if n.endswith('.html')})
        for page,item in contract.items():
            scripts=re.findall(r'<script[^>]+src="([^"]+)"',assets[page].read_text('utf8'))
            self.assertEqual(scripts,item['ordered_scripts'],page)
            self.assertEqual([n for n in scripts if n not in assets],item['generated_scripts'],page)
            self.assertTrue(all('://' not in n and '..' not in Path(n).parts for n in scripts))

    def test_archive_index(self):
        rows=json.loads((ROOT/'docs/history/artifact-index.json').read_bytes())['directories']
        for row in rows:
            if 'archived_to' in row:
                self.assertFalse(row['references'])
                self.assertFalse((ROOT/row['path']).exists())
                target=(ROOT/row['archived_to']).resolve()
                self.assertTrue(target.is_relative_to(ROOT/'archive/historical-builds'))
                self.assertTrue(target.is_dir())

    def test_imports_do_not_execute_builds(self):
        import subprocess,sys,tempfile,os
        modules=['geography.build','national.japan.japan','national.japan.version_jp','sources.extract_eia','sources.extract_ember']
        with tempfile.TemporaryDirectory() as td:
            code=';'.join('import src.jingweizhi.'+m for m in modules)
            env={**os.environ,'PYTHONPATH':str(ROOT)+os.pathsep+str(ROOT/'.deps'),'JING_OFFLINE':'1','PYTHONDONTWRITEBYTECODE':'1'}
            subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=td,env=env,check=True)
            self.assertFalse(list(Path(td).iterdir()))
