"""Build the eight-domain browsing catalogue from the existing versioned snapshot."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import argparse,csv,json,math,re
from pathlib import Path

from ..common.paths import ROOT
from .config import load_config, apply_config
DOMAINS=[d['label'] for d in load_config()[0]]
# Explicit country membership, separate from ISO codes for dependent territories.
COUNTRIES=set('AFG ALB DZA AND AGO ATG ARG ARM AUS AUT AZE BHS BHR BGD BRB BLR BEL BLZ BEN BTN BOL BIH BWA BRA BRN BGR BFA BDI CPV KHM CMR CAN CAF TCD CHL COL COM COG COD CRI CIV HRV CUB CYP CZE DNK DJI DMA DOM ECU EGY SLV GNQ ERI EST SWZ ETH FJI FIN FRA GAB GMB GEO DEU GHA GRC GRD GTM GIN GNB GUY HTI HND HUN ISL IND IDN IRN IRQ IRL ISR ITA JAM JPN JOR KAZ KEN KIR PRK KOR KWT KGZ LAO LVA LBN LSO LBR LBY LIE LTU LUX MDG MWI MYS MDV MLI MLT MHL MRT MUS MEX FSM MDA MCO MNG MNE MAR MOZ MMR NAM NRU NPL NLD NZL NIC NER NGA MKD NOR OMN PAK PLW PAN PNG PRY PER PHL POL PRT QAT ROU RUS RWA KNA LCA VCT WSM SMR STP SAU SEN SRB SYC SLE SGP SVK SVN SLB SOM ZAF SSD ESP LKA SDN SUR SWE CHE SYR TJK TZA THA TLS TGO TON TTO TUN TUR TKM TUV UGA UKR ARE GBR USA URY UZB VUT VEN VNM YEM ZMB ZWE PSE VAT'.split())
CANDIDATES=json.loads((ROOT/'config/indicator-candidates.json').read_text('utf8'))
EXCLUDED=re.compile(r'forecast|projection|budget|预测|预算|计划值',re.I)
def parse(path):return json.loads(path.read_text(encoding='utf-8-sig').split('=',1)[1].strip().rstrip(';'))

def _require(condition,message):
    """Keep formal-input validation active when Python runs with -O."""
    if not condition:raise ValueError(message)

def select_points(series,flags,year=None):
    points=[(int(y),v) for y,v in series.items() if (year is None or int(y)==int(year)) and isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and not EXCLUDED.search(flags.get(str(y),''))]
    return max(points,default=None)
def rank_rows(points):
    rows=sorted(points,key=lambda r:(-r['value'],r['id']))
    previous=None;rank=0
    for n,row in enumerate(rows,1):
        if previous is None or row['value']!=previous:rank=n
        row['rank']=rank;previous=row['value']
    return rows

def build(root):
    root=Path(root);world=parse(root/'nations.js');result={'domains':DOMAINS,'countries':sorted(COUNTRIES & world['ent'].keys()),'metrics':{},'audit':[],'scope':'沿用既有收录范围，未收录中国大陆及港澳台独立条目。国家排名排除地区、属地及区域汇总；数值大小不表示优劣。'}
    result['extra']=json.loads((ROOT/'data/curated/strength-extra.json').read_text('utf8'))
    from ..sources.official import eurostat
    eu=list(eurostat())
    result['extra'].extend(m for _,m in eu if m['id']!='ESTAT.MOTORWAY')
    for item in result['extra']:
        key=item['id'];counts={};seen=set()
        _require(isinstance(item.get('sha'),str) and re.fullmatch('[a-f0-9]{64}',item['sha']) is not None,f'{key}: invalid source SHA256')
        _require(any(item is m for _,m in eu) or (item.get('source')=='USGS' and item.get('terms')=='Public Domain' and item.get('url')=='https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf') or (item.get('source')=='EIA' and item.get('terms')=='Public Domain' and item.get('url') in ('https://api.eia.gov/bulk/INTL.zip','https://www.eia.gov/opendata/bulk/INTL.zip')) or (item.get('source') in ('WDI','Ember') and item.get('terms')=='CC BY-4.0'),f'{key}: source license is not approved')
        _require(item.get('source') in ('WDI','Ember','EIA','USGS','Eurostat') and isinstance(item.get('url'),str) and item['url'].startswith('https://'),f'{key}: invalid source or URL')
        if item['source']=='WDI':_require(item['sha']==world['metrics']['NY.GDP.MKTP.CD']['sha'],f'{key}: WDI source hash mismatch')
        _require(key not in world['metrics'],f'{key}: extension conflicts with an existing metric')
        for iso,y,v,note in item['values']:
            _require(iso in world['ent'],f'{key}: unknown entity {iso}')
            _require(2021<=y<=2025,f'{key}: year out of range {y}')
            _require((iso,y) not in seen,f'{key}: duplicate observation {iso}/{y}')
            _require(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v),f'{key}: non-finite or non-numeric value for {iso}/{y}')
            seen.add((iso,y));counts[str(y)]=counts.get(str(y),0)+1
            world['obs'].setdefault(iso,{}).setdefault(key,{})[str(y)]=v
            world['flags'].setdefault(iso,{}).setdefault(key,{})[str(y)]=note
        item.update(counts=counts,entities=len({i for i,y in seen}),obs=len(seen))
        world['metrics'][key]=item
    extensions=json.loads((ROOT/'data/curated/strength-extensions.json').read_text('utf8'))
    extensions.extend((n,m['id'],m['label']) for n,m in eu)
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
            groups={}
            for mode in ['latest',*map(str,years)]:
                points=[]
                for i in result['countries']:
                    p=select_points(by_entity[i],flags[i],None if mode=='latest' else mode)
                    if p:points.append({'id':i,'year':p[0],'value':p[1],'flag':flags[i].get(str(p[0]),'')})
                groups[mode]=rank_rows(points)
            latest={}
            for i in world['ent']:
                p=select_points(by_entity[i],flags[i])
                if p:latest[i]={'year':p[0],'value':p[1],'flag':flags[i].get(str(p[0]),'')}
            audit.update(decision='新增' if any(m['id']==key for m in result['extra']) else '复用',entities=len(latest),countries=len(groups['latest']),years=years)
            result['metrics'][key]={'domain':domain,'label':label,'unit':meta['unit'],'years':years,'latest':latest,'rankings':groups}
        result['audit'].append(audit)
    apply_config(result)
    text=json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':'))
    (root/'strength-data.js').write_text('const STRENGTH_DATA='+text+';',encoding='utf8')
    with (root/'strength-audit.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['领域','指标代码','指标','处理','有值实体数','有值国家数','观测年份'])
        for r in result['audit']:w.writerow([r['domain'],r['id'],r['label'],r['decision'],r['entities'],r['countries'],' '.join(map(str,r['years']))])
    return result

def validate(root):
    root=Path(root);stored=parse(root/'strength-data.js');actual=build_in_memory(root)
    _require(stored==actual,'strength data is stale')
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
