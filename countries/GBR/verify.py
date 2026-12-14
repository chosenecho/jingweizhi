"""Offline release checks. No government files, add-on libraries or network needed."""
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode=True
from build import build,encoded

def check(test,message):
    if not test:
        raise ValueError(str(message))

def main():
    doc=build()
    check(encoded()==Path(__file__).with_name('profile.json').read_bytes(),'Run build.py after reviewing changes')
    check(doc['id']=='GBR' and len(doc['cases'])==3,'country or cases')
    refs={s['id']:s for s in doc['sources']}
    check(len(refs)==len(doc['sources'])==42,'source count')
    used=set()
    for s in refs.values():
        check(all(s[k] for k in ('title','org','released','terms','id')),s)
        check(s['url'].startswith('https://') and re.fullmatch('[0-9a-f]{64}',s['sha256']),s)
    check([s['domain'] for s in doc['sections']]==list(range(1,16)),'domains')
    for s in doc['sections']+doc['cases']:
        check(s['sources'] and s['text'] and s['limit'],s)
        used.update(s['sources'])
    V={}
    full=points=0
    years={str(i) for i in range(2021,2026)}
    for s in doc['series']:
        name=s['name']
        check(name not in V and s['domain'] in range(1,16),name)
        check(all(s[k] for k in ('unit','period','locator','note','source','kind')),name)
        values=V[name]=s['values']
        check(values and set(values)<=years|{'2026'},name)
        used.add(s['source'])
        for y,ref in s.get('refs',{}).items():
            check(y in values,ref)
            used.add(ref['source'])
        check(all(type(x) in (int,float) and math.isfinite(x) for x in values.values()),name)
        full+=years<=values.keys()
        points+=len(values)
    check(used==refs.keys(),(used^refs.keys()))
    check({s['domain'] for s in doc['series']}==set(range(1,16)),'domain without series')
    check(len(V)==159 and full>=120,'release size')
    def eq(total,*parts,tol=0):
        for y,x in V[total].items():
            t=sum(V[p][y] for p in parts)
            check(abs(t-x)<=tol,(total,y,t,x))
    eq('英国年中人口','英国0 至 15 岁人口','英国16 至 64 岁人口','英国65 岁及以上人口')
    eq('英国报送机场旅客总吞吐量','英国报送机场到离港旅客量','英国报送机场过境旅客量')
    eq('大不列颠机动车合计行驶里程','大不列颠主要道路行驶里程','大不列颠次要道路行驶里程',tol=.11)
    eq('英国港口国际吞吐量','英国港口国际进口量','英国港口国际出口量',tol=.002)
    eq('英国港口国内吞吐量','英国港口沿海运输吞吐量','英国港口单港运输吞吐量',tol=.002)
    eq('英国港口吞吐量','英国港口国际吞吐量','英国港口国内吞吐量',tol=.002)
    eq('英国官方发展援助总额','英国双边官方发展援助','英国多边官方发展援助',tol=.002)
    for kind in ('货物','服务','商品及服务'):
        a='英国'+kind
        eq(a+'出口',a+'贸易差额',a+'进口',tol=1)
    for y in years:
        for s in doc['series']:
            if s['unit']=='2024=100':
                check(s['values']['2024']==100,s['name'])
        check(abs(V['英国燃料净进口量'][y]/V['英国一次能源内陆总消费加船用燃料'][y]*100-V['英国燃料进口依赖度'][y])<.01,('import',y))
        check(abs(V['英国境内难民费用计入援助金额'][y]/V['英国官方发展援助总额'][y]*100-V['英国境内难民费用占援助比重'][y])<.001,('ODA',y))
    check('2021' not in V['英国境内货运调查货运量'],'survey break')
    check('2026' not in V['英国年平均气温'] and V['英国夏季平均气温']['2026']==16.51,'unfinished year')
    check(sum(V['英格兰防洪保护改善的物业数量'].values())==61898,'protection')
    check(V['大不列颠铁路货物周转量']['2026']==16055.496 and V['大不列颠铁路客运量']['2026']==1829.468,'ORR')
    for y,share in [('2025',5.46),('2026',5.33)]:
        check(round(V['英国公共部门国防职能总支出'][y]/V['英国公共部门服务支出合计'][y]*100,2)==share,y)
    print(f"GBR OK | 15 domains, {len(refs)} sources, {len(V)} series, {full} complete 2021-25, {points} values, 3 cases")

if __name__=='__main__':
    main()
