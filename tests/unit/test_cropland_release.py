import csv
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from src.jingweizhi.sources import cropland_release as release


class CroplandReleaseTest(unittest.TestCase):
    def test_each_value_and_missing_cell_matches_archive(self):
        data = json.loads(release.INPUT.read_text(encoding='utf8'))
        meta = data['source']
        name, member = meta['local_file'].split('!/', 1)
        with (release.ROOT / name).open('rb') as f:
            self.assertEqual(hashlib.file_digest(f, 'sha256').hexdigest(), meta['source_sha256'])
        with zipfile.ZipFile(release.ROOT / name) as z:
            original = list(csv.reader(io.StringIO(z.read(member).decode('utf-8-sig'))))
        index = original[4].index('2024')
        selected = {r[1]: r for r in original[5:] if r and r[1] in release.COUNTRIES}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(release.build(tmp), 194)
            with (Path(tmp) / release.OUTPUT).open(encoding='utf-8-sig', newline='') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual({r['iso3'] for r in rows}, release.COUNTRIES)
            self.assertFalse({'CHN', 'HKG', 'MAC', 'TWN'} & {r['iso3'] for r in rows})
            self.assertEqual(sum(r['status'] == 'observed' for r in rows), 188)
            self.assertEqual({r['iso3'] for r in rows if r['status'] == 'missing'},
                             {'FSM', 'ISL', 'LIE', 'MCO', 'NIC'})
            self.assertEqual([r['iso3'] for r in rows if r['status'] == 'entity_absent'], ['VAT'])
            for row in rows:
                self.assertEqual(row['value'], selected[row['iso3']][index] if row['iso3'] in selected else '')
                self.assertEqual(row['flag'], '')
                self.assertEqual(row['year'], '2024')
                self.assertEqual(row['license'], 'CC BY 4.0')
                self.assertEqual(row['source_sha256'], meta['source_sha256'])

    def test_rejects_modified_values_flags_scope_and_provenance(self):
        for field, value in [('value', '999'), ('flag', 'A'), ('iso3', 'CHN')]:
            data = json.loads(release.INPUT.read_text(encoding='utf8'))
            data['observations'][0][field] = value
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / 'bad.json'
                p.write_text(json.dumps(data), encoding='utf8')
                with self.assertRaises(ValueError):
                    release.build(tmp, p)
        for field, value in [('source_sha256', '0' * 64), ('license', 'unknown'), ('year', 2025)]:
            data = json.loads(release.INPUT.read_text(encoding='utf8'))
            data['source'][field] = value
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / 'bad.json'
                p.write_text(json.dumps(data), encoding='utf8')
                with self.assertRaises(ValueError):
                    release.build(tmp, p)


if __name__ == '__main__':
    unittest.main()
