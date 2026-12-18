"""Local integration checks for the isolated domain-data pilot."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.deps/domain-ingest'))
import duckdb


class DomainPilotTest(unittest.TestCase):
    def test_rebuild_and_trace(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'result'
            env = dict(os.environ, PYTHONPATH=str(ROOT / '.deps/domain-ingest'))
            cmd = [sys.executable, str(ROOT / 'src/jingweizhi/sources/domain_pilot.py'), '--output', str(out)]
            subprocess.run(cmd, cwd=ROOT, env=env, check=True, capture_output=True)
            report = json.loads((out / 'report.json').read_text(encoding='utf-8'))
            self.assertEqual(report['assets'], 1442)
            cat = sqlite3.connect(out / 'catalog.sqlite')
            self.assertEqual(cat.execute('pragma integrity_check').fetchone()[0], 'ok')
            self.assertEqual(cat.execute('select count(*) from item where asset_id not in (select id from asset)').fetchone()[0], 0)
            self.assertEqual(cat.execute("select count(*) from issue where category='invalid_pdf_signature'").fetchone()[0], 1)
            cat.close()
            db = duckdb.connect(str(out / 'pilot.duckdb'), read_only=True)
            raw = duckdb.connect(str(ROOT / 'evidence/sources/grokbot-domain-20261216/data.duckdb'), read_only=True)
            expected = {'population': 151, 'trade': 8867, 'electricity': 576}
            for dataset, count in expected.items():
                self.assertEqual(db.execute('select count(*) from observation where dataset_id=?', [dataset]).fetchone()[0], count)
                self.assertEqual(db.execute('select count(*)-count(distinct source_key) from observation where dataset_id=?', [dataset]).fetchone()[0], 0)
                member, table = db.execute('select member,raw_table from dataset where id=?', [dataset]).fetchone()
                self.assertEqual(raw.execute('select count(*) from item where member=? and table_name=?', [member,table]).fetchone()[0], 1)
            self.assertEqual(db.execute("select count(*) from observation where dataset_id='trade' and value_num is null and missing_reason='Not applicable'").fetchone()[0], 336)
            pop = db.execute("select value_raw from observation where dataset_id='population' and period='1950'").fetchone()[0]
            self.assertEqual(pop, raw.execute("select PopTotal from raw_d63d2f61e39d3f0efbecf658 where Time='1950'").fetchone()[0])
            db.execute('ATTACH ? AS source (READ_ONLY)', [str(ROOT / 'evidence/sources/grokbot-domain-20261216/data.duckdb')])
            comparisons = [
                ("select entity_code,period,value_raw from observation where dataset_id='population'", "select LocID,Time,PopTotal from source.main.raw_d63d2f61e39d3f0efbecf658"),
                ("select entity_code,period,value_raw from observation where dataset_id='trade'", "select Economy,Year,\"Millions of US$ at current prices\" from source.main.raw_e0cab95c6e9ad398900a39bc where Economy='156' and Year in ('2020','2021','2022')"),
                ("select entity_code,period,value_raw from observation where dataset_id='electricity'", "select \"ISO 3 code\",Date,\"Generation (TWh)\" from source.main.raw_f554c2189c0f93e7271bfd78 where \"ISO 3 code\"='CHN' and substring(Date,1,4) in ('2020','2021','2022')"),
            ]
            for left, right in comparisons:
                for a,b in [(left,right),(right,left)]:
                    self.assertEqual(db.execute(f'select count(*) from (({a}) except all ({b}))').fetchone()[0], 0)
            raw.close()
            db.close()
            self.assertNotEqual(subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True).returncode, 0)

if __name__ == '__main__':
    unittest.main()
