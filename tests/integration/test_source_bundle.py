"""Copy the actual source archive allowlist and prove it imports without research round6."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import manage


class SourceBundleTests(unittest.TestCase):
    def test_source_bundle_closes_new_dependencies(self):
        files = manage.sources()
        for name in ['round6_import.py','src/jingweizhi/indicators/build.py','data/curated/official-indicators.json','data/curated/official-directory.json']:
            self.assertIn(name, files)
        self.assertFalse(any(name.startswith('research/round6/') for name in files))
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)/'source'
            manage.copy(manage.ROOT, folder, files)
            env = {**os.environ,'PYTHONPATH':str(folder),'PYTHONUTF8':'1'}
            command = "from src.jingweizhi.common.assets import web_sources; assert 'japan-ui.js' in web_sources(); import importlib.util; assert importlib.util.find_spec('src.jingweizhi.geography.regions'); assert importlib.util.find_spec('src.jingweizhi.national.country'); from strength import DOMAINS; from round6_import import eurostat; from src.jingweizhi.pipeline.integrate import validate_inputs; validate_inputs('"+str(folder/'config/releases/organized-inputs.json').replace('\\','/')+"'); assert len(DOMAINS)==8; assert len(list(eurostat()))==3"
            subprocess.run([sys.executable,'-X','utf8','-c',command],cwd=td,env=env,check=True)
            subprocess.run([sys.executable,str(folder/'manage.py'),'--help'],cwd=td,env=env,check=True,stdout=subprocess.DEVNULL)
