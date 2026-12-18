"""Explicit outputs stay separate and source paths survive a different CWD."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from src.jingweizhi.common.paths import ROOT
from src.jingweizhi.common.output import table,writejs

class OutputTests(unittest.TestCase):
    def test_writers_are_explicit(self):
        with tempfile.TemporaryDirectory() as td, sqlite3.connect(':memory:') as db:
            root=Path(td)
            a,b=root/'a',root/'b'
            a.mkdir();b.mkdir()
            for folder,value in [(a,1),(b,2)]:
                table(folder,db,f'select {value} as value','sample')
                writejs(folder,'SAMPLE',{'value':value})
            self.assertEqual((a/'sample.csv').read_text('utf-8-sig'),'value\n1\n')
            self.assertEqual((b/'sample.csv').read_text('utf-8-sig'),'value\n2\n')
            self.assertEqual((a/'SAMPLE.js').read_text('utf8'),'const SAMPLE={"value":1};')

    def test_nonfinite_script_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):writejs(td,'SAMPLE',float('nan'))
            self.assertFalse((Path(td)/'SAMPLE.js').exists())

    def test_independent_cwd(self):
        with tempfile.TemporaryDirectory() as td:
            env={**os.environ,'PYTHONPATH':os.pathsep.join([str(ROOT),str(ROOT/'.deps')]),'JING_OFFLINE':'1','PYTHONDONTWRITEBYTECODE':'1'}
            script="""
from src.jingweizhi.common.paths import ROOT
from src.jingweizhi.sources.acquire import ROOT as cache
from src.jingweizhi.national.country import enrolled,OUT
from src.jingweizhi.world.world_series import specs
assert cache==ROOT/'evidence/sources'
assert OUT==ROOT/'atlas'
assert enrolled()[0]=='JPN'
assert specs()
"""
            subprocess.run([sys.executable,'-X','utf8','-c',script],cwd=td,env=env,check=True)
            for entry in ['country.py','evaluate.py','global_build.py','audit.py']:
                subprocess.run([sys.executable,str(ROOT/entry),'--help'],cwd=td,env=env,check=True,stdout=subprocess.DEVNULL)
            self.assertEqual(list(Path(td).iterdir()),[])

    def test_source_cache_import_and_offline_miss_do_not_create_directories(self):
        from unittest.mock import patch
        from src.jingweizhi.sources import acquire
        with tempfile.TemporaryDirectory() as td:
            missing=Path(td)/'missing-cache'
            with patch.object(acquire,'ROOT',missing),patch.dict(os.environ,{'JING_OFFLINE':'1'}):
                with self.assertRaises(FileNotFoundError):acquire.get('missing','https://example.com/data')
            self.assertFalse(missing.exists())

    def test_repository_paths_are_anchored(self):
        import ast
        owned={'atlas','work','evidence','research','countries','countries.txt','sources.lock.json','baseline.csv','extended.tsv','indicators.tsv','jp-month-files.txt','district-files.txt','additional_inputs.txt'}
        for path in (ROOT/'src/jingweizhi').rglob('*.py'):
            for node in ast.walk(ast.parse(path.read_text('utf8'))):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='Path' and node.args:
                    arg=node.args[0]
                    if isinstance(arg,ast.Constant) and isinstance(arg.value,str):
                        self.assertNotIn(arg.value.split('/')[0],owned,str(path))

    def test_global_writer_override_does_not_mutate_default(self):
        from src.jingweizhi.world import global_build
        before=global_build.OUT
        with tempfile.TemporaryDirectory() as td,sqlite3.connect(':memory:') as db:
            global_build.table(db,'select 3 as value','sample',root=td)
            global_build.writejs('SAMPLE',{'value':3},root=td)
            self.assertTrue((Path(td)/'sample.csv').exists())
            self.assertTrue((Path(td)/'SAMPLE.js').exists())
        self.assertEqual(global_build.OUT,before)
