"""Check the EGY release without network access, caches or external packages."""
from pathlib import Path
import math
import re
import sys
sys.dont_write_bytecode=True
from build import build,encoded

def check(condition,label):
    if not condition:
        raise ValueError(str(label))

def main():
    data=build()
    check(encoded()==Path(__file__).with_name('profile.json').read_bytes(),'Rebuild after checking changes')
    check(data['id']=='EGY' and len(data['cases'])==3,'chapter')
    check([s['domain'] for s in data['sections']]==list(range(1,16)),'analysis')
    check(set(s['domain'] for s in data['series'])==set(range(1,16))-{13},'coverage')
    refs={s['id']:s for s in data['sources']}
    check(len(refs)==len(data['sources'])==27,'source count')
    for k,s in refs.items():
        check(s['title'] and s['org'] and s['terms'] and s['released'] and s['url'].startswith('https://'),k)
        if s['sha256'] is not None:
            check(re.fullmatch('[a-f0-9]{64}',s['sha256']),k)
    used=set()
    for s in data['sections']+data['cases']:
        check(s['text'] and s['sources'] and s['limit'],s)
        used.update(s['sources'])
    V={}
    points=complete=latest=0
    years={str(y) for y in range(2021,2026)}
    for s in data['series']:
        name=s['name']
        check(name not in V and all(s[k] for k in ('kind','unit','period','note','locator')),name)
        vals=V[name]=s['values']
        check(vals and vals.keys()<=years|{'2026'},name)
        check(all(type(x) in (int,float) and math.isfinite(x) for x in vals.values()),name)
        used.add(s['source'])
        for y,r in s.get('refs',{}).items():
            check(y in vals,y)
            used.add(r['source'])
        complete+=years<=vals.keys()
        latest+='2026' in vals
        points+=len(vals)
    check(used==refs.keys(),used^refs.keys())
    check((len(V),complete,latest,points)==(125,70,67,552),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))



    eq('年中总人口','年中男性人口','年中女性人口')
    eq('货物出口收入','石油类出口收入','非石油出口收入',tol=1)
    eq('货物进口付款','石油类进口付款','非石油进口付款',tol=1)
    eq('经常转移净额','官方经常转移净额','私人经常转移净额',tol=1)
    eq('经常账户差额','货物贸易差额','服务贸易差额','投资收益净额','经常转移净额',tol=2)
    eq('现价最终消费','现价私人消费','现价公共消费',tol=.11)
    eq('现价国内需求','现价最终消费','现价投资',tol=.11)
    for y,n in V['补贴、赠款及社会福利合计'].items():
        check(n>sum(V[k][y] for k in ['财政补贴','财政赠款','财政社会福利支出']),('of which',y))
    for k in ['小麦','玉米','稻米','高粱','大麦']:
        if k+'饲用及残差' in V and k+'食用、种用及工业消费量' in V:
            eq(k+'国内消费量',k+'饲用及残差',k+'食用、种用及工业消费量')
    for y,n in V['年中总人口'].items():
        check(abs(V['年中城镇人口'][y]*100/n-V['年中城镇人口比重'][y])<.051,y)
    for k in ['货物','服务']:
        for y,n in V[k+'贸易差额'].items():
            check(abs(n-V[k+'出口收入'][y]+V[k+'进口付款'][y])<=1,(k,y))
    check(V['苏伊士运河服务收入']['2026']==4396 and V['运河过境船次']['2025']==12758,'reference periods')
    check(abs(100*(V['四月铁路货运量']['2025']+V['三月铁路货运量']['2025'])/1000-122.34)<1e-6,'two-month total')
    check(sum(bool(s['sha256']) for s in refs.values())==7,'input hashes')

    print(f'EGY OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()

