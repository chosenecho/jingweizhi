"""Negative checks for direction, period, identity, unit and exact decimal preservation."""
import unittest
from tests.integration.map_inventory import audit_exports


class ExportAuditTest(unittest.TestCase):
    def test_every_and_only_reported_pairs(self):
        edge = dict(id='trade:USA:CAN:2025', country='USA', host='CAN',
                    object_id='topic:exports:CAN', source_id='topic:exports',
                    type='货物出口', value='0', unit='USD', date='2025')
        entities = {'USA', 'CAN'}
        flows = {('USA', 'CAN'): '0'}

        def audit(edges, expected=flows):
            audit_exports(dict(relations=edges, relation_coverage={'trade': len(edges)}),
                          entities, expected)

        audit([edge])
        for change in [{'date': '2024'}, {'unit': 'EUR'}, {'country': 'CAN'},
                       {'value': '1'}, {'object_id': 'topic:exports:USA'},
                       {'host': 'ZZZ'}, {'source_id': 'other'}, {'type': '进口'}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit([dict(edge, **change)])
        for rows in [[], [edge, edge]]:
            with self.assertRaises(ValueError):
                audit(rows)
        with self.assertRaises(ValueError):
            audit([edge], {})
