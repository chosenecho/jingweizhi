"""Point eligibility is shared by latest, ranking and export metadata."""
import copy
import unittest

from src.jingweizhi.indicators.build import (
    comparison_rows, exclusion_reason, partition_points, select_points,
)


class PointExclusionTests(unittest.TestCase):
    bureau = 'Data source: Bureau of Budget and Planning, Office of Planning and Statistics'
    survey = ('Source and notes: Somalia National Bureau of Statistics: '
              'Integrated Household Budget Survey, · Ministry of Posts and Telecommunications.')

    def test_only_the_names_are_ignored(self):
        for note in (self.bureau, self.survey, self.bureau.upper() + ' / ' + self.survey):
            self.assertIsNone(exclusion_reason(note))
            for marker in ('budget', 'Forecast', 'projections', '预算', '预测', '计划值'):
                for mixed in (note + '; ' + marker, marker + ': ' + note):
                    with self.subTest(note=mixed):
                        self.assertTrue(exclusion_reason(mixed))
        for other in ('Household Budget Survey', 'Bureau of Budget and PlanningX', 'Budget plan'):
            self.assertIn('预算', exclusion_reason(other))

    def test_source_names_keep_five_observations_and_raw_flags(self):
        for entity, series, note in (
            ('PLW', {'2021': 1.95, '2022': 1.927, '2023': 1.907, '2024': 1.883}, self.bureau),
            ('SOM', {'2022': 27.6}, self.survey),
        ):
            flags = dict.fromkeys(series, note)
            original = copy.deepcopy((series, flags))
            latest, ranks, excluded = comparison_rows(
                {entity: series}, {entity: flags}, [entity], list(map(int, series)))
            self.assertEqual(excluded, {})
            self.assertEqual(latest[entity]['year'], int(max(series)))
            self.assertEqual(ranks['latest'], ranks[max(series)])
            for year, value in series.items():
                self.assertEqual(ranks[year], [dict(id=entity, year=int(year), value=value,
                                                    flag=note, rank=1)])
            self.assertEqual((series, flags), original)

    def test_projected_values_are_retained_only_in_raw_series(self):
        series = {'2021': 99.6, '2022': 99.2, '2023': 99.5, '2024': 99.9}
        flags = dict.fromkeys(series, 'modeled estimates follow linear projections')
        original = copy.deepcopy((series, flags))
        latest, ranks, excluded = comparison_rows(
            {'IND': series}, {'IND': flags}, ['IND'], list(map(int, series)))
        self.assertEqual(latest, {})
        self.assertFalse(any(ranks.values()))
        self.assertEqual(set(excluded['IND']), set(series))
        for reason in excluded['IND'].values():
            self.assertIn('预测', reason)
        self.assertEqual((series, flags), original)

    def test_missing_is_distinct_from_excluded_and_zero(self):
        series = {'2021': 0, '2022': None, '2023': False, '2024': float('nan'), '2025': 0}
        flags = dict.fromkeys(series, '预算')
        flags['2021'] = self.survey
        eligible, excluded = partition_points(series, flags)
        self.assertEqual(eligible, {2021: 0})
        self.assertEqual(set(excluded), {'2025'})
        self.assertEqual(select_points(series, flags), (2021, 0))
        self.assertIsNone(select_points(series, flags, '2025'))
        latest, ranks, reasons = comparison_rows(
            {'A': series, 'B': {'2021': 1}}, {'A': flags, 'B': {}}, ['A'], range(2021, 2026))
        self.assertEqual(reasons, {'A': excluded})
        self.assertEqual(set(latest), {'A', 'B'})
        self.assertEqual(ranks['latest'], [dict(id='A', rank=1, **latest['A'])])
        self.assertEqual(ranks['2025'], [])
