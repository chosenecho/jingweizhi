"""Write generated tables and scripts to an explicit output directory."""
import csv
import json
from pathlib import Path


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def table(root, connection, sql, name):
    cursor = connection.execute(sql)
    with (Path(root) / (name + '.csv')).open('w', newline='', encoding='utf-8-sig') as stream:
        writer = csv.writer(stream)
        writer.writerow([column[0] for column in cursor.description])
        writer.writerows(cursor)


def writejs(root, key, value, file=None):
    (Path(root) / ((file or key) + '.js')).write_text(
        'const ' + key + '=' + dump(value) + ';', encoding='utf8')
