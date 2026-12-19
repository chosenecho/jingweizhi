"""Fixed-fixture tests for browsing selections and published ranks."""
import unittest,sys
SITE="atlas"
from src.jingweizhi.indicators.build import select_points,rank_rows,build_in_memory,parse
from pathlib import Path
class SelectionTests(unittest.TestCase):
    def test_latest(self):self.assertEqual(select_points({'2024':4,'2026':6,'2025':5},{'2026':'预算'}),(2025,5))
    def test_zero_and_missing(self):
        self.assertEqual(select_points({'2024':0},{}),(2024,0));self.assertIsNone(select_points({'2024':None},{}));self.assertIsNone(select_points({'2024':4},{},2023))
    def test_nonfinite(self):self.assertIsNone(select_points({'2024':float('nan'),'2025':float('inf'),'2026':True},{}))
    def test_estimates(self):self.assertEqual(select_points({'2024':3},{'2024':'估计'}),(2024,3))
    def test_competition_rank(self):
        rows=rank_rows([{'id':'B','value':2},{'id':'A','value':3},{'id':'C','value':2},{'id':'D','value':0}]);self.assertEqual([r['rank'] for r in rows],[1,2,2,4])
    def test_negative(self):self.assertEqual([r['value'] for r in rank_rows([{'id':'B','value':-2},{'id':'A','value':0}])],[0,-2])
    def test_published(self):
        root=Path(SITE)
        if not (root/'strength-data.js').exists():self.skipTest('No local generated site')
        d=build_in_memory(root);self.assertEqual(d,parse(root/'strength-data.js'))
        for k,m in d['metrics'].items():
            for mode,rows in m['rankings'].items():
                self.assertTrue(all(r['id'] in d['countries'] for r in rows));self.assertEqual(len(rows),len({r['id'] for r in rows}))
                if mode!='latest':self.assertTrue(all(r['year']==int(mode) for r in rows))
        self.assertNotIn('ABW',d['countries']);self.assertNotIn('CHN',d['countries']);self.assertIn('USA',d['countries'])
    def test_ember(self):
        root=Path(SITE)
        if not (root/'strength-data.js').exists():self.skipTest('No local generated site')
        d=parse(root/'strength-data.js');m=d['metrics'].get('EMBER.GEN.TWH')
        if not m:self.skipTest('Snapshot predates Ember integration')
        meta=next(x for x in d['extra'] if x['id']=='EMBER.GEN.TWH')
        self.assertEqual(meta['terms'],'CC BY-4.0');self.assertEqual(meta['source'],'Ember')
        self.assertEqual(meta['obs'],1045);self.assertEqual(meta['entities'],209)
        self.assertEqual(m['latest']['USA']['value'],4519.79)
        self.assertEqual(m['latest']['USA']['year'],2025)
        self.assertEqual(len(m['rankings']['2025']),185)
        self.assertTrue(all(2021<=v[1]<=2025 for v in meta['values']))
if __name__=='__main__':
    if len(sys.argv)>1 and Path(sys.argv[1]).is_dir():SITE=sys.argv.pop(1)
    unittest.main()
