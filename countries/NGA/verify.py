"""Check the NGA release without network access, caches or external packages."""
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
    check(data['id']=='NGA' and len(data['cases'])==3,'chapter')
    check([s['domain'] for s in data['sections']]==list(range(1,16)),'analysis')
    check(set(s['domain'] for s in data['series'])==set(range(1,16)),'coverage')
    refs={s['id']:s for s in data['sources']}
    check(len(refs)==len(data['sources'])==20,'source count')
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
    check((len(V),complete,latest,points)==(174,120,84,758),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))



    eq('年中总人口（联合国推计）','年中男性人口（联合国推计）','年中女性人口（联合国推计）',tol=.003)
    eq('出生人口（联合国推计）','死亡人口（联合国推计）','人口自然增长量（联合国推计）',tol=.003)

    for s in ('','（前三季度）'):
        eq('市场价格实际国内生产总值'+s,'基本价格实际国内生产总值'+s,'实际产品间接税净额'+s,tol=.025)
        eq('货物贸易总额'+s,'货物进口额'+s,'货物离岸出口额'+s,tol=.002)
        eq('货物离岸出口额'+s,'货物进口额'+s,'货物贸易差额'+s,tol=.002)
        eq('货物离岸出口额'+s,'原油出口额'+s,'原油以外商品出口额'+s,tol=.002)
    for s in ('','（一季度）'):
        eq('道路事故合计'+s,'致命道路事故'+s,'严重道路事故'+s,'轻微道路事故'+s)
        eq('道路事故伤亡合计'+s,'道路事故受伤'+s,'道路事故死亡'+s)
    for y,n in V['获粮食生产支持的农民'].items():
        check(V['其中获支持的女性农民'][y]<=n,'care')
    check(V['尼日利亚铁路公司货运量']['2025']==181520+210570+130540+110480,'rail')
    check(V['尼日利亚铁路公司客运量']['2025']==929553+989793+1028839+940476,'rail')
    check(abs(100*V['已安装电表的活跃注册客户']['2025']/V['活跃注册电力客户']['2025']-V['电力客户装表率']['2025'])<.01,'meter')
    check(V['联邦签署预算总额']['2026']==68.32 and V['联邦支出预算提案']['2026']==58.18,'act')

    print(f'NGA OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()

