"""Module routing, asset mapping and migration equivalence regressions."""
import ast
import json
import tempfile
import unittest
from pathlib import Path
from src.jingweizhi.common.paths import ROOT
from src.jingweizhi.common.assets import web_sources


class ModuleLayoutTests(unittest.TestCase):
    def test_entrypoint_registry(self):
        registry = json.loads((ROOT/'docs/modules.json').read_bytes())['compatibility_entrypoints']
        self.assertEqual(len(registry),64)
        for entry, module in registry.items():
            source = (ROOT/entry).read_text('utf8')
            self.assertIn('"'+module+'"',source)
            self.assertIn('alter_sys=True',source)
            self.assertTrue((ROOT/(module.replace('.','/')+'.py')).is_file())

    def test_internal_imports_use_package(self):
        names = {Path(p).stem for p in json.loads((ROOT/'docs/modules.json').read_bytes())['compatibility_entrypoints']}
        for path in (ROOT/'src').rglob('*.py'):
            for node in ast.walk(ast.parse(path.read_text('utf8'))):
                if isinstance(node,ast.ImportFrom) and not node.level:
                    self.assertNotIn(node.module,names,str(path))
                if isinstance(node,ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name,names,str(path))

    def test_all_modules_compile(self):
        for folder in ['src','tests']:
            for path in (ROOT/folder).rglob('*.py'):
                compile(path.read_text('utf8'),str(path),'exec')

    def test_public_assets_match_baseline(self):
        # Public filenames remain flat while the source has one directory per feature.
        paths = web_sources()
        self.assertGreater(len(paths),40)
        self.assertIn('japan-ui.js',paths)
        self.assertEqual(paths['japan-ui.js'].parent.name,'japan')
        for name,path in paths.items():
            self.assertEqual(name,path.name)
            self.assertEqual(len(path.relative_to(ROOT/'web').parts),2)

    def test_duplicate_public_asset_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for group,name in [('one','app.js'),('two','APP.js')]:
                (root/group).mkdir()
                (root/group/name).touch()
            with self.assertRaisesRegex(ValueError,'Duplicate public filename'):
                web_sources(root)
