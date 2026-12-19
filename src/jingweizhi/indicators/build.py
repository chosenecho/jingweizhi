"""Build the eight-domain browsing catalogue from the existing versioned snapshot."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import argparse,csv,json,math,re
from pathlib import Path

from ..common.paths import ROOT
from .config import load_config, apply_config
from .client import client_bytes
DOMAINS=[d['label'] for d in load_config()[0]]
# Explicit country membership, separate from ISO codes for dependent territories.
COUNTRIES=set('AFG ALB DZA AND AGO ATG ARG ARM AUS AUT AZE BHS BHR BGD BRB BLR BEL BLZ BEN BTN BOL BIH BWA BRA BRN BGR BFA BDI CPV KHM CMR CAN CAF TCD CHL COL COM COG COD CRI CIV HRV CUB CYP CZE DNK DJI DMA DOM ECU EGY SLV GNQ ERI EST SWZ ETH FJI FIN FRA GAB GMB GEO DEU GHA GRC GRD GTM GIN GNB GUY HTI HND HUN ISL IND IDN IRN IRQ IRL ISR ITA JAM JPN JOR KAZ KEN KIR PRK KOR KWT KGZ LAO LVA LBN LSO LBR LBY LIE LTU LUX MDG MWI MYS MDV MLI MLT MHL MRT MUS MEX FSM MDA MCO MNG MNE MAR MOZ MMR NAM NRU NPL NLD NZL NIC NER NGA MKD NOR OMN PAK PLW PAN PNG PRY PER PHL POL PRT QAT ROU RUS RWA KNA LCA VCT WSM SMR STP SAU SEN SRB SYC SLE SGP SVK SVN SLB SOM ZAF SSD ESP LKA SDN SUR SWE CHE SYR TJK TZA THA TLS TGO TON TTO TUN TUR TKM TUV UGA UKR ARE GBR USA URY UZB VUT VEN VNM YEM ZMB ZWE PSE VAT'.split())
CANDIDATES=json.loads((ROOT/'config/indicator-candidates.json').read_text('utf8'))
SUPPLEMENT_YEARS=range(2021,2027)
EXCLUDED=re.compile(r'forecast|projection|budget|预测|预算|计划值',re.I)
SOURCE_NAMES=re.compile(
    r'\b(?:Bureau of Budget and Planning|Integrated Household Budget Survey)\b',
    re.I | re.ASCII,
)
def parse(path):return json.loads(path.read_text(encoding='utf-8-sig').split('=',1)[1].strip().rstrip(';'))

def _require(condition,message):
    """Keep formal-input validation active when Python runs with -O."""
    if not condition:raise ValueError(message)

def exclusion_reason(note):
    """Ignore only the two source names, keeping any other qualifiers."""
    match = EXCLUDED.search(SOURCE_NAMES.sub(' ', note or ''))
    if not match:
        return None
    term = match.group().lower()
    kind = {'budget': '预算', '预算': '预算', '计划值': '计划值'}.get(term, '预测或推算')
    return f'脚注含{kind}标记，按比较口径排除'


def partition_points(series, flags):
    eligible, excluded = {}, {}
    for year, value in series.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            continue
        reason = exclusion_reason(flags.get(str(year)))
        if reason:
            excluded[str(year)] = reason
        else:
            eligible[int(year)] = value
    return eligible, excluded


def select_points(series, flags, year=None):
    eligible, _ = partition_points(series, flags)
    selected = max(eligible, default=None) if year is None else int(year)
    return (selected, eligible[selected]) if selected in eligible else None


def comparison_rows(by_entity, flags, countries, years):
    groups = {'latest': [], **{str(y): [] for y in years}}
    latest, excluded = {}, {}
    members = set(countries)
    for entity, series in by_entity.items():
        eligible, reasons = partition_points(series, flags[entity])
        if reasons:
            excluded[entity] = reasons
        if not eligible:
            continue
        newest = max(eligible)
        for year, value in eligible.items():
            point = {'year': year, 'value': value, 'flag': flags[entity].get(str(year), '')}
            if year == newest:
                latest[entity] = point
            if entity in members:
                groups[str(year)].append({'id': entity, **point})
                if year == newest:
                    groups['latest'].append({'id': entity, **point})
    return latest, {k: rank_rows(rows) for k, rows in groups.items()}, excluded

def rank_rows(points):
    rows=sorted(points,key=lambda r:(-r['value'],r['id']))
    previous=None;rank=0
    for n,row in enumerate(rows,1):
        if previous is None or row['value']!=previous:rank=n
        row['rank']=rank;previous=row['value']
    return rows

def apply_missing_notes(world, catalog, source):
    """Preserve annual notes on empty cells without inventing values or exclusions."""
    _require(source.get('member') == 'WDIfootnote.csv' and source.get('source') == 'WDI',
             'unknown missing-note source')
    for row in source['entries']:
        entity, key, year = row['id'], row['key'], row['year']
        ref = f'{entity}/{key}/{year}'
        _require(entity in world['ent'] and key in catalog and
                 type(year) is int and year in SUPPLEMENT_YEARS, f'{ref}: invalid missing-note key')
        meta = world['metrics'][key]
        for field in ('source', 'release', 'file', 'sha', 'url', 'terms', 'terms_url'):
            _require(source.get(field) and source[field] == meta.get(field),
                     f'{ref}: missing-note source mismatch ({field})')
        _require(str(year) not in world['obs'].get(entity, {}).get(key, {}),
                 f'{ref}: expected a missing observation')
        _require(all(isinstance(row.get(f), str) and row[f].strip() for f in ('note', 'reading')),
                 f'{ref}: invalid missing-note text')
        notes = catalog[key].setdefault('missingNotes', {}).setdefault(entity, {})
        _require(str(year) not in notes, f'{ref}: duplicate missing note')
        notes[str(year)] = {f: row[f] for f in ('note', 'reading')}


def apply_supplements(world, extras):
    """Merge verified gap-fill observations without creating new metrics or entities."""
    path=ROOT/'data/curated/indicator-supplements.json'
    _require(path.is_file(), 'missing formal indicator supplement input')
    data=json.loads(path.read_bytes())
    _require(data.get('schema_version')==1 and isinstance(data.get('observations'),list),
             'invalid indicator supplement manifest')
    extra_by_id={x['id']:x for x in extras}
    existing_extra={(item['id'],iso,str(year)):(value,note)
                    for item in extras for iso,year,value,note in item['values']}
    changed_base=0
    for index,row in enumerate(data['observations'],1):
        ref=f'indicator supplement {index}'
        key=row['metric_id']; entity=row['entity']; year=row['year']
        value=row['value']; note=row['flag_note']
        _require(type(year) is int and year in SUPPLEMENT_YEARS, f'{ref}: year out of range')
        _require(entity in world['ent'], f'{ref}: unknown entity {entity}')
        _require(isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value),
                 f'{ref}: non-finite or non-numeric value')
        _require(isinstance(note,str) and note.strip(), f'{ref}: missing provenance note')
        _require(exclusion_reason(note) is None, f'{ref}: supplement note would be excluded')
        if key in world['metrics']:
            existing_value=world['obs'].get(entity,{}).get(key,{}).get(str(year))
            existing_note=world['flags'].get(entity,{}).get(key,{}).get(str(year))
            if existing_value is not None:
                _require(existing_value==value and existing_note==note,
                         f'{ref}: conflicts with existing {entity}/{key}/{year}')
                continue
            world['obs'].setdefault(entity,{}).setdefault(key,{})[str(year)]=value
            world['flags'].setdefault(entity,{}).setdefault(key,{})[str(year)]=note
            changed_base+=1
            world.setdefault('totals',{})[str(year)]=world.get('totals',{}).get(str(year),0)+1
        elif key in extra_by_id:
            cell=(key,entity,str(year))
            if cell in existing_extra:
                existing_value,existing_note=existing_extra[cell]
                _require(existing_value==value and existing_note==note,
                         f'{ref}: conflicts with existing {entity}/{key}/{year}')
                continue
            extra_by_id[key]['values'].append([entity,year,value,note])
            existing_extra[cell]=(value,note)
        else:
            raise ValueError(f'{ref}: unknown formal metric {key}')
    return changed_base


def build(root):
    root=Path(root);world=parse(root/'nations.js');result={'domains':DOMAINS,'countries':sorted(COUNTRIES & world['ent'].keys()),'metrics':{},'audit':[],'scope':'沿用既有收录范围，未收录中国大陆及港澳台独立条目。国家排名排除地区、属地及区域汇总；数值大小不表示优劣。'}
    result['extra']=json.loads((ROOT/'data/curated/strength-extra.json').read_text('utf8'))
    from ..sources.official import eurostat
    from ..sources.uis import load as load_uis
    eu=list(eurostat())
    result['extra'].extend(m for _,m in eu if m['id']!='ESTAT.MOTORWAY')
    uis=load_uis()
    result['extra'].append(uis)
    if apply_supplements(world, result['extra']):
        nations='const WORLD_DATA='+json.dumps(world,ensure_ascii=False,separators=(',',':'))+';'
    else:
        nations=None
    for item in result['extra']:
        key=item['id'];counts={};seen=set()
        _require(isinstance(item.get('sha'),str) and re.fullmatch('[a-f0-9]{64}',item['sha']) is not None,f'{key}: invalid source SHA256')
        _require(item is uis or any(item is m for _,m in eu) or (item.get('source')=='USGS' and item.get('terms')=='Public Domain' and item.get('url')=='https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf') or (item.get('source')=='EIA' and item.get('terms')=='Public Domain' and item.get('url') in ('https://api.eia.gov/bulk/INTL.zip','https://www.eia.gov/opendata/bulk/INTL.zip')) or (item.get('source') in ('WDI','Ember') and item.get('terms')=='CC BY-4.0'),f'{key}: source license is not approved')
        _require((item is uis or item.get('source') in ('WDI','Ember','EIA','USGS','Eurostat')) and isinstance(item.get('url'),str) and item['url'].startswith('https://'),f'{key}: invalid source or URL')
        if item['source']=='WDI':_require(item['sha']==world['metrics']['NY.GDP.MKTP.CD']['sha'],f'{key}: WDI source hash mismatch')
        _require(key not in world['metrics'],f'{key}: extension conflicts with an existing metric')
        for iso,y,v,note in item['values']:
            _require(iso in world['ent'],f'{key}: unknown entity {iso}')
            _require(y in SUPPLEMENT_YEARS,f'{key}: year out of range {y}')
            _require((iso,y) not in seen,f'{key}: duplicate observation {iso}/{y}')
            _require(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v),f'{key}: non-finite or non-numeric value for {iso}/{y}')
            seen.add((iso,y));counts[str(y)]=counts.get(str(y),0)+1
            world['obs'].setdefault(iso,{}).setdefault(key,{})[str(y)]=v
            world['flags'].setdefault(iso,{}).setdefault(key,{})[str(y)]=note
        item.update(counts=counts,entities=len({i for i,y in seen}),obs=len(seen))
        world['metrics'][key]=item
    extensions=json.loads((ROOT/'data/curated/strength-extensions.json').read_text('utf8'))
    extensions.extend((n,m['id'],m['label']) for n,m in eu)
    extensions.append((3,uis['id'],uis['label']))
    candidates=[r for r in CANDIDATES if r[2]!='国防支出总额']
    existing={k for d,k,label in candidates if k}
    for d,k,label in extensions:
        if k not in existing:candidates.append((d,k,label));existing.add(k)
    if 'MS.MIL.TOTL.P1' in existing:candidates=[r for r in candidates if r[1] or r[2]!='现役兵力']
    for domain,key,label in candidates:
        meta=world['metrics'].get(key);audit={'domain':DOMAINS[domain],'id':key,'label':label,'decision':'待补充','entities':0,'countries':0,'years':[]}
        if meta:
            by_entity={i:world['obs'].get(i,{}).get(key,{}) for i in world['ent']}
            flags={i:world['flags'].get(i,{}).get(key,{}) for i in world['ent']}
            years=sorted({int(y) for a in by_entity.values() for y in a})
            latest,groups,excluded=comparison_rows(by_entity,flags,result['countries'],years)
            audit.update(decision='新增' if any(m['id']==key for m in result['extra']) else '复用',entities=len(latest),countries=len(groups['latest']),years=years)
            result['metrics'][key]={'domain':domain,'label':label,'unit':meta['unit'],'years':years,'latest':latest,'rankings':groups,'excluded':excluded}
        result['audit'].append(audit)
    apply_config(result)
    notes = json.loads((ROOT/'data/curated/indicator-missing-notes.json').read_text('utf8'))
    # A verified supplement can now fill a cell that previously carried a
    # WDI missing-data footnote. The footnote describes the old empty cell, so
    # keep it only where the cell is still empty.
    notes = dict(notes)
    notes['entries'] = [row for row in notes['entries']
                        if str(row['year']) not in world['obs'].get(row['id'], {}).get(row['key'], {})]
    apply_missing_notes(world, result['metrics'], notes)
    text=json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    (root/'strength-data.js').write_text('const STRENGTH_DATA='+text+';',encoding='utf8')
    (root/'strength-index.js').write_bytes(client_bytes(result))
    if nations is not None:
        (root/'nations.js').write_text(nations,encoding='utf8')
    with (root/'strength-audit.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['领域','指标代码','指标','处理','有值实体数','有值国家数','观测年份'])
        for r in result['audit']:w.writerow([r['domain'],r['id'],r['label'],r['decision'],r['entities'],r['countries'],' '.join(map(str,r['years']))])
    return result

def validate(root):
    root=Path(root);stored=parse(root/'strength-data.js');actual=build_in_memory(root)
    _require(stored==actual,'strength data is stale')
    _require((root/'strength-index.js').read_bytes() == client_bytes(stored),
             'strength browser index is stale')
    _require(set(range(8))=={m['domain'] for m in stored['metrics'].values()},'strength domains are incomplete')
    import tempfile,shutil
    with tempfile.TemporaryDirectory() as td:
        dest=Path(td);shutil.copyfile(root/'nations.js',dest/'nations.js');build(dest)
        _require((root/'strength-audit.csv').read_bytes()==(dest/'strength-audit.csv').read_bytes(),'strength audit is stale')

def build_in_memory(root):
    # Build in an isolated directory so verification cannot repair stale published files.
    import tempfile,shutil
    with tempfile.TemporaryDirectory() as td:
        dest=Path(td);shutil.copyfile(root/'nations.js',dest/'nations.js');return build(dest)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',nargs='?',type=Path,default=(WORKSPACE_ROOT / 'atlas'));p.add_argument('--check',action='store_true');a=p.parse_args()
    if a.check:validate(a.root)
    else:
        r=build(a.root);print('关键指标',len(r['metrics']),'待补充',sum(x['decision']=='待补充' for x in r['audit']))
