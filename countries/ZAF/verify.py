"""Check the South African release without network access, caches or external packages."""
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
    check(data['id']=='ZAF' and len(data['cases'])==3,'chapter')
    check([s['domain'] for s in data['sections']]==list(range(1,16)),'analysis')
    check(set(s['domain'] for s in data['series'])==set(range(1,16)),'coverage')
    refs={s['id']:s for s in data['sources']}
    check(len(refs)==len(data['sources'])==23,'source count')
    for k,s in refs.items():
        check(s['title'] and s['org'] and s['terms'] and s['released'] and s['url'].startswith('https://'),k)
        if k not in ('crops',):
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
    check((len(V),complete,latest,points)==(162,121,52,716),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))


    eq('年中总人口','0至14岁人口','15至64岁人口','65岁及以上人口')
    for p in ('','前九个月'):
        for n in ('货运量','旅客出行量','客运收入','货运收入'):
            eq(p+'陆运合计'+n,p+'铁路'+n,p+'公路'+n,tol=2)
    for p in ('','前十个月'):
        for y,n in V[p+'国内可供配电量'].items():
            delta=n-V[p+'发电量'][y]-V[p+'进口电量'][y]+V[p+'电厂及辅助系统用电量'][y]+V[p+'出口电量'][y]
            check(abs(delta)<=4,(p,y,delta))
    for n in ('离港旅客量','飞机降落架次'):
        eq('ACSA合计'+n,*['ACSA'+k+n for k in ('国内','国际','区域','非定期')])
    for crop in ('商业玉米','大豆','小麦'):
        for y,n in V[crop+'单产'].items():
            check(abs(n-V[crop+'产量'][y]/V[crop+'播种面积'][y])<.0051,(crop,y))
    for k in ('GDP','商品服务出口','商品服务进口','制造业增加值'):
        check(abs(V['现价'+k]['2022']-V['实际'+k]['2022'])<=.01,(k,'base year'))
    check(V['一般政府国防职能支出']['2025']==56714 and V['Transnet集装箱处理量']['2026']==4048,'reporting cutoff')
    check(V['前九个月铁路货运量']['2026']==131025 and V['年中总人口']['2026']==63522380,'recent series')
    print(f'ZAF OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()
