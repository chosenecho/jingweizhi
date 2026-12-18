import json
from pathlib import Path
import subprocess
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import manage
from src.jingweizhi.geography import map_vectors as shapes
from src.jingweizhi.pipeline.map_benchmark import benchmark
from src.jingweizhi.pipeline.verify import sha, verified_database


class AssemblyTests(unittest.TestCase):
    def setUp(self):
        self.line = (dict(type='LineString', coordinates=[[1, 2], [4, 5]]), 'LineString')
        self.formal = self.enterContext(patch.object(shapes, '_formal_shapes', return_value=[self.line]))
        self.lock = json.loads(json.dumps(shapes.lock_shapes()))

    def test_exact_replay_and_full_validation_restored(self):
        with patch.object(shapes, '_check_shape', side_effect=AssertionError):
            with shapes.replay_shapes(self.lock):
                self.assertEqual(shapes.geometry_info(*self.line), self.lock['results'][0])
                with self.assertRaisesRegex(ValueError, 'repeated'):
                    shapes.geometry_info(*self.line)
            with self.assertRaises(AssertionError):
                shapes.geometry_info(*self.line)

    def test_missing_extra_or_changed_geometry(self):
        with self.assertRaisesRegex(ValueError, 'Unused'), shapes.replay_shapes(self.lock):
            pass
        with self.assertRaisesRegex(ValueError, 'Unknown'), shapes.replay_shapes(self.lock):
            shapes.geometry_info(self.line[0], 'Polygon')
        self.formal.return_value = [self.line, self.line]
        with self.assertRaises(ValueError), shapes.replay_shapes(self.lock):
            pass
        self.formal.return_value = [(dict(type='LineString', coordinates=[[1, 2], [4, 6]]), 'LineString')]
        with self.assertRaisesRegex(ValueError, 'mismatch'), shapes.replay_shapes(self.lock):
            pass

    def test_altered_anchor_rejected(self):
        self.lock['results'][0][0] = [2, 3]
        with self.assertRaisesRegex(ValueError, 'mismatch'), shapes.replay_shapes(self.lock):
            pass


class DeliveryTests(unittest.TestCase):
    def test_verified_database_read_only_and_fallback(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        path = root / 'data.sqlite'
        db = sqlite3.connect(path)
        db.execute('CREATE TABLE sample (id INTEGER PRIMARY KEY)')
        db.execute('INSERT INTO sample VALUES (42)')
        db.commit()
        db.close()
        digest = sha(path)
        if hasattr(sqlite3.Connection, 'deserialize'):
            with self.assertRaisesRegex(ValueError, 'changed'):
                verified_database(path, '0' * 64)
        for fallback in (False, True):
            if fallback:
                (root / 'data.sqlite-shm').touch()
            db = verified_database(path, digest)
            try:
                self.assertEqual(db.execute('SELECT * FROM sample').fetchall(), [(42,)])
                if fallback:
                    self.assertTrue(db.execute('PRAGMA database_list').fetchone()[2])
                with self.assertRaises(sqlite3.OperationalError):
                    db.execute('DELETE FROM sample')
            finally:
                db.close()
        self.assertEqual(sha(path), digest)

    def test_local_browsers_and_explicit_live_only(self):
        self.assertNotIn('map_real_service.py', manage.MAP_BROWSERS)
        self.assertEqual(len(set(manage.MAP_BROWSERS)), len(manage.MAP_BROWSERS))
        for name in ('geometry', 'layers', 'population', 'views', 'topics', 'night', 'online', 'platform'):
            self.assertIn('map_' + name + '_browser.py', manage.MAP_BROWSERS)

    def test_serial_benchmark_preserves_failure_and_runs_remaining_budgets(self):
        site = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (site / 'SHA256SUMS.txt').write_bytes(b'test')
        output = site / 'reports'
        order = []

        def simulate(root, script, site, *args):
            report = args[-1]
            order.append(report.stem)
            if report.stem == 'optimized':
                self.assertIn('--optimized', args)
            count = dict(original=2, optimized=2, capacity=3, matrix=12)[report.stem]
            report.write_text(json.dumps({'runs':[{}] * count, 'pass': report.stem != 'original'}))
            if report.stem == 'original':
                raise subprocess.CalledProcessError(1, script)

        with self.assertRaises(SystemExit):
            benchmark(site, output, simulate)
        self.assertEqual(order, ['original', 'optimized', 'capacity', 'matrix'])
        summary = json.loads((output / 'summary.json').read_bytes())
        self.assertFalse(summary['pass'])
        self.assertEqual([r['pass'] for r in summary['results'].values()], [False, True, False, True])
