"""Derive directed relations from adopted directory facts, without fetching originals."""
import re
from collections import Counter
from datetime import date


_ORGANIZATIONS = {'official-WTO', 'official-OECD', 'official-G20', 'official-BRICS', 'official-ASEAN'}
_BASES = {'raf', 'canada_bases', 'jmsdf_org', 'jgsdf_na', 'jgsdf_nea', 'jgsdf_ea',
          'jgsdf_ma', 'jgsdf_wa', 'jasdf_north', 'jasdf_center', 'jasdf_centerkanto',
          'jasdf_west', 'jasdf_south'}
_LICENSES = {
    **dict.fromkeys(_ORGANIZATIONS, '仅列事实与出处，原网页转载许可未确认。'),
    **dict.fromkeys(_BASES | {'nato'}, '公开事实整理，原站内容版权保留'),
    'au_members': '官方成员事实整理，原站版权保留',
    'crs_2024': '美国政府作品，报告声明在美国不受版权保护。仅整理 CRS 自编事实表。',
}


def _status(key, detail):
    if key == 'nato':
        match = re.match(r'(\d{4}) 年加入(?: · |$)', detail)
        if match:
            return '成员', match[1]
    elif key == 'au_members':
        # OAU accession may precede AU formation. Keep that fact in detail only.
        if detail.startswith('加入OAU或AU日期 '):
            return '成员', None
    elif key == 'crs_2024':
        return '管理或使用', None
    elif key in _BASES:
        return '目录关联', None
    else:
        status, _, start = detail.partition(' · 自 ')
        if status == '观察员（申请加入）':
            status = '观察员'
        if status in {'成员', '观察员', '伙伴', '候选', '关键伙伴', '潜在成员', '加入程序已结束'}:
            return status, date.fromisoformat(start).isoformat() if start else None
    raise ValueError(f'Unreviewed relation status for {key}: {detail}')


def build_relations(directory):
    """Use the entity-filtered directory. Never infer rights or current deployment."""
    sources, edges = {}, {}
    skipped = Counter()
    for row in directory['records']:
        if row['category'] not in ('军事基地', '国际组织'):
            continue
        key = row['source']
        base = row['category'] == '军事基地'
        if base and not row.get('user'):
            skipped['未列使用方'] += 1
            continue
        if key not in _LICENSES:
            skipped['未审查来源'] += 1
            continue
        source = directory['sources'][key]
        if source.get('license') != _LICENSES[key]:
            skipped['许可变化'] += 1
            continue
        if base != (key in _BASES or key == 'crs_2024'):
            raise ValueError('Unexpected relation category: ' + key)
        if not re.fullmatch('[a-f0-9]{64}', source.get('sha256', '')):
            raise ValueError('Missing or invalid source SHA256: ' + key)
        if not row['source_url'].startswith('https://'):
            raise ValueError('Invalid source link: ' + key)
        date.fromisoformat(source['retrieved'])
        sources[key] = {k: source[k] for k in ('title', 'url', 'date', 'note', 'license', 'retrieved', 'sha256')}
        status, start = _status(key, row['arrangement'])
        country = row['user'] if base else row['host']
        if not all(re.fullmatch('[A-Z]{3}', code) for code in (country, row['host'])):
            raise ValueError('Invalid relation endpoint: ' + row['id'])
        edge = dict(id='relation:' + row['id'], object_id=row['id'], type=status,
                    country=country, host=row['host'] if base else None, name=row['name'],
                    organization_id=None if base else key, operator=None, ownership=None,
                    detail=row['arrangement'], source_id=key, source_url=row['source_url'],
                    date=row.get('date') or source['date'], retrieved=source['retrieved'],
                    valid_from=start, valid_to=None, historical=key == 'crs_2024')
        if edges.setdefault(edge['id'], edge) != edge:
            raise ValueError('Conflicting relation: ' + edge['id'])
    relations = [edges[k] for k in sorted(edges)]
    coverage = dict(count=len(relations), by_type=dict(Counter(e['type'] for e in relations)),
                    by_source=dict(Counter(e['source_id'] for e in relations)),
                    skipped=dict(sorted(skipped.items())),
                    note='仅含已审核目录关系。关系示意不表示实际路线、当前部署或权属。')
    return dict(relations=relations, relation_sources=dict(sorted(sources.items())), relation_coverage=coverage)
