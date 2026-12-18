"""Replay the three 2025 national digital extracts. No network or writes by default."""
from pathlib import Path
from decimal import Decimal
import argparse
import csv
import hashlib
import json
import math

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'work/p11-digital'
TRIAL=json.loads((ROOT/'work/phase10-world/data.js').read_text('utf8').split('=',1)[1].strip().removesuffix(';'))
NAMES=TRIAL['names']
GDP=[r['id'] for r in TRIAL['metrics']['NY.GDP.MKTP.CD']['years']['2024'][:20]]
assert len(NAMES)==194 and len(set(GDP))==20
LOCK={
    'oecd-bb.csv':'2151628e61a2aa615bbd054e0ae060e14fa6cd19520c481737f7404061c78e61',
    'oecd-use.csv':'7f17972257bdd745fc9da1ffdbc155aa12318dccacc10ddc906ef1134a415026',
    'euro-users.json':'df10500fb3e24ff63221cf8f749058b5db9aa61f66b76560910280a7f5fa6e18',
    'euro-info.html':'996c7003c1d4a64d66b44700f1969fe5d2557096b4f9a54fcaef5373cf78416c',
    'wb-i.json':'7955d16f6dc3c6b9ad34c28bcf8ac3afe44549f8a921531f1af41e07c16bc79e',
    'wb-b.json':'8e5d7190192c9e8981cffa16978c8c7781aeb7feb0c82f23b31dd110dde245f5',
    'euro-terms.html':'4a5d661e19c451886bbc4999221ed9052f9fe5ac79a96cbeefea360e48940c5b',
}
OECD_URL='https://sdmx.oecd.org/public/rest/v1/data/OECD.STI.DEP,{}/?startPeriod=2025&endPeriod=2025&format=csvfilewithlabels'
EU_URL='https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_ci_ifp_iu?lang=en&time=2025&unit=PC_IND&indic_is=I_IU3&ind_type=IND_TOTAL'
EU_ISO=dict(zip('BE BG CZ DK DE EE IE EL ES FR HR IT CY LV LT LU HU MT NL AT PL PT RO SI SK FI SE IS NO CH UK BA ME MK AL RS TR'.split(),
                'BEL BGR CZE DNK DEU EST IRL GRC ESP FRA HRV ITA CYP LVA LTU LUX HUN MLT NLD AUT POL PRT ROU SVN SVK FIN SWE ISL NOR CHE GBR BIH MNE MKD ALB SRB TUR'.split(),strict=True))


def verify(name,url):
    p=OUT/name
    meta=json.loads((OUT/(name+'.meta')).read_bytes())
    assert meta['url']==meta['final_url']==url
    assert meta['retrieved'][:10]=='2026-12-15' and meta['bytes']==p.stat().st_size
    assert hashlib.sha256(p.read_bytes()).hexdigest()==LOCK[name]==meta['sha']
    return p


def oecd(fixed):
    file='oecd-bb.csv' if fixed else 'oecd-use.csv'
    flow='DSD_BB_DATABASE@DF_BB_TEL_DATABASE,2.0' if fixed else 'DSD_ICT_HH_IND@DF_IND,1.2'
    url=OECD_URL.format(flow)
    filters=(dict(NETWORK_TYPE='FBB',MEASURE='SUB',NETWORK_ACCESS_MODE='_T',NETWORK_SPEED='_Z',UNIT_MEASURE='100HB')
             if fixed else dict(MEASURE='C5B_I',UNIT_MEASURE='PT_POP',GEO_AREA='_Z',AGE='Y16T74',SEX='_T',
                                EDUCATION_LEVEL='_T',INCOME_GROUP='_T',EMP_STATUS='_T',BREAKDOWN_V7_HH='IND_TOTAL'))
    filters.update(FREQ='A',TIME_PERIOD='2025')
    vals=[]
    with verify(file,url).open(encoding='utf-8-sig',newline='') as fp:
        for r in csv.DictReader(fp):
            iso=r['REF_AREA']
            if iso not in NAMES or not all(r[k]==v for k,v in filters.items()):continue
            assert r['UNIT_MULT']=='0' and r['OBS_STATUS']=='A' and r['OBS_VALUE']
            assert r['Measure']==('Subscriptions' if fixed else 'Individuals using the internet - last 3 m')
            if not fixed:assert r['Age']=='From 16 to 74 years'
            flags=[]
            for suffix in ('','_2','_3'):
                field='OBS_STATUS'+suffix
                if r.get(field):
                    flags.append(field+'='+r[field]+' · '+r['Observation status'+suffix.replace('_',' ')])
            number=float(r['OBS_VALUE'])
            assert Decimal(str(number))==Decimal(r['OBS_VALUE'])
            vals.append([iso,2025,number,' / '.join(flags)])
    dataset='Broadband and telecom databases' if fixed else 'ICT Access and Usage by Individuals'
    return dict(id='OECD.FBB.100HB' if fixed else 'OECD.ICT.C5B.I.16T74',
                base='IT.NET.BBND.P2' if fixed else 'IT.NET.USER.ZS',
                label='每百人固定宽带订阅数 · OECD' if fixed else '16—74 岁互联网使用率 · OECD',
                unit='每百人' if fixed else '%',source='OECD',
                release='SDMX '+flow+' · 2026-12-15 采集',url=url,sha=LOCK[file],
                terms='OECD (2026), '+dataset+', OECD Data Explorer, '+url+' (accessed on 2026-12-15). 筛选及中文标注。保留第三方限制，未核准公开再分发。https://www.oecd.org/en/about/terms-conditions.html',
                guide=('按年度、全部固定宽带接入方式及每百居民订阅数取原表总列。非季度平均，未汇总分速率或分技术列。订阅数不等同用户覆盖率，与 WDI 的原始发布及修订时间可能不同。'
                       if fixed else '个人调查中 16—74 岁受访人群过去三个月内使用互联网的比例。与 WDI 全人口基准分母不同，各国调查覆盖也可能存在差异。不可用于填补全人口值。'),values=sorted(vals))


def euro():
    d=json.loads(verify('euro-users.json',EU_URL).read_bytes())
    verify('euro-info.html','https://ec.europa.eu/eurostat/cache/metadata/en/isoc_i_esms.htm')
    verify('euro-terms.html','https://ec.europa.eu/eurostat/help/copyright-notice')
    assert d['id']==['freq','indic_is','unit','ind_type','geo','time'] and d['size']==[1,1,1,1,44,1]
    assert d['updated']=='2026-04-17T11:00:00+0200' and not d.get('status')
    for key,code in dict(freq='A',indic_is='I_IU3',unit='PC_IND',ind_type='IND_TOTAL',time='2025').items():
        assert d['dimension'][key]['category']['index']=={code:0}
    vals=[]
    for geo,i in d['dimension']['geo']['category']['index'].items():
        if str(i) not in d['value'] or geo not in EU_ISO:continue
        iso=EU_ISO[geo]
        if iso in NAMES:vals.append([iso,2025,d['value'][str(i)],''])
    return dict(id='ESTAT.ISOC.IU3.16T74',base='IT.NET.USER.ZS',label='16—74 岁互联网使用率 · Eurostat',unit='%',
                source='Eurostat',release='ISOC_CI_IFP_IU · 2026-04-17',url=EU_URL,sha=LOCK['euro-users.json'],
                terms='Eurostat, Individuals — internet use, 10.2908/ISOC_CI_IFP_IU，2026-12-15 采集。原表筛选、实体编码与中文标注。保留第三方限制，未核准公开再分发。https://ec.europa.eu/eurostat/help/copyright-notice',
                guide='欧洲 ICT 家庭及个人调查，16—74 岁个人过去三个月使用互联网的比例。全体指调查范围内全体个人。与 WDI 人口分母不同，与 OECD 存在同源重叠，原始发布精度也可能不同，不拼接、不平均。',
                values=sorted(vals))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--build',action='store_true')
    args=parser.parse_args()
    series=[oecd(True),oecd(False),euro()]
    for suffix,key in [('i','IT.NET.USER.ZS'),('b','IT.NET.BBND.P2')]:
        url='https://api.worldbank.org/v2/country/all/indicator/'+key+'?date=2025&format=json&per_page=500'
        meta,rows=json.loads(verify('wb-'+suffix+'.json',url).read_bytes())
        assert meta['pages']==1 and len(rows)==meta['total']
        live={r['countryiso3code'] for r in rows if r['countryiso3code'] in NAMES and r['value'] is not None}
        assert live=={r['id'] for r in TRIAL['metrics'][key]['years'].get('2025',[])}
    for item in series:
        obs=item['values']
        codes={r[0]for r in obs}
        assert len(codes)==len(obs) and codes<=set(NAMES)
        assert all(y==2025 and math.isfinite(v) and 0<=v<=100 and isinstance(note,str) for _,y,v,note in obs)
        baseline={r['id'] for r in TRIAL['metrics'][item['base']]['years'].get('2025',[])}
        print(item['id'],len(codes),len(codes.intersection(GDP)),len(codes-baseline),len((codes-baseline).intersection(GDP)))
    fixed,oecd_user,euro_user=[{r[0]:r[2] for r in item['values']} for item in series]
    assert len(fixed)==44 and set(GDP)-fixed.keys()=={'RUS','IDN','SAU','IND'}
    common=oecd_user.keys()&euro_user.keys()
    combined=oecd_user.keys()|euro_user.keys()
    assert len(common)==28 and len(combined)==40
    assert max(abs(oecd_user[k]-euro_user[k]) for k in common)<0.005
    assert len(combined-baseline)==34 and len((combined-baseline).intersection(GDP))==9
    out=OUT/'extra.json'
    if args.build:
        with out.open('x',encoding='utf8') as fp:json.dump(series,fp,ensure_ascii=False,indent=2,allow_nan=False)
    assert json.loads(out.read_bytes())==series
