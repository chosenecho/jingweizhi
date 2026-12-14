"""Deterministic property checks for indicator selection, ranks and validation."""
import math
import random
import subprocess
import sys
import unittest

from src.jingweizhi.indicators.build import _require, rank_rows, select_points


class IndicatorPropertyTests(unittest.TestCase):
    def test_latest_selection_matches_reference(self):
        rng = random.Random(0x51EC7)
        markers = ['', 'estimate', 'forecast', '预算', '计划值']
        for _ in range(300):
            years = rng.sample(range(1980, 2031), rng.randrange(0, 16))
            series = {}
            flags = {}
            for year in years:
                series[str(year)] = rng.choice([None, True, float('nan'), float('inf'), rng.randint(-50, 100)])
                flags[str(year)] = rng.choice(markers)
            allowed = [
                (int(year), value)
                for year, value in series.items()
                if isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
                and not any(marker in flags[year].lower() for marker in ('forecast', 'projection', 'budget'))
                and not any(marker in flags[year] for marker in ('预测', '预算', '计划值'))
            ]
            self.assertEqual(select_points(series, flags), max(allowed, default=None))
            for selected_year in rng.sample(range(1980, 2031), 3):
                exact_year = [point for point in allowed if point[0] == selected_year]
                self.assertEqual(select_points(series, flags, selected_year), max(exact_year, default=None))

    def test_competition_ranks_follow_strictly_greater_count(self):
        rng = random.Random(0xA11CE)
        for size in range(1, 60):
            points = [
                {'id': f'ID-{index:03}', 'value': rng.randint(-20, 20)}
                for index in range(size)
            ]
            rows = rank_rows(points)
            self.assertEqual(rows, rank_rows(list(reversed(points))))
            self.assertEqual([row['value'] for row in rows], sorted((row['value'] for row in points), reverse=True))
            for row in rows:
                self.assertEqual(row['rank'], 1 + sum(other['value'] > row['value'] for other in points))

    def test_production_validation_remains_active_under_optimized_python(self):
        code = '\n'.join([
            'from src.jingweizhi.indicators.build import _require',
            'try:',
            '    _require(False, "rejected")',
            'except ValueError as error:',
            '    if str(error) != "rejected": raise RuntimeError("wrong validation error")',
            'else:',
            '    raise RuntimeError("validation was disabled")',
        ])
        completed = subprocess.run([sys.executable, '-O', '-c', code], capture_output=True, text=True)
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_validation_rejects_invalid_observation_values(self):
        for value in (None, True, float('nan'), float('inf'), float('-inf')):
            with self.subTest(value=value), self.assertRaises(ValueError):
                _require(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value), 'invalid')


if __name__ == '__main__':
    unittest.main()
