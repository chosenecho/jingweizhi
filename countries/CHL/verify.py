"""Check the CHL release without network access, caches or external packages."""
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
    check(data['id']=='CHL' and len(data['cases'])==3,'chapter')
    check([s['domain'] for s in data['sections']]==list(range(1,16)),'analysis')
    check(set(s['domain'] for s in data['series'])==set(range(1,16)),'coverage')
    refs={s['id']:s for s in data['sources']}
    check(len(refs)==len(data['sources'])==23,'source count')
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
    check((len(V),complete,latest,points)==(153,128,67,746),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))



    eq('年中总人口','年中男性人口','年中女性人口')
    eq('年中总人口','0 至 14 岁人口','15 至 64 岁人口','65 岁及以上人口')
    eq('航空客运量·总计','航空客运量·国际','航空客运量·国内')
    for prefix in ('','前十个月'):
        eq(prefix+'城际公路收费通行总量',*[prefix+s for s in ['小汽车及轻型货车收费通行量','带挂车小汽车及轻型货车通行量','双轴卡车及客车收费通行量','三轴及以上卡车与客车收费通行量','摩托车等收费通行量']])
        eq(prefix+'圣地亚哥地铁客运量',prefix+'圣地亚哥地铁普通票类客流',prefix+'圣地亚哥地铁学生及合并优惠票客流')
    for k in V:
        if k.startswith('不变价'):
            check(V[k]['2025']==V[k.replace('不变价','现价')]['2025'],k)
        if k.startswith(('前十个月','前八个月')):
            for y,v in V[k[4:]].items():
                check(V[k][y]<=v,(k,y))
    for y,v in V['移动互联网接入'].items():
        check(v==sum(V[str(g)+'G 移动接入'].get(y,0) for g in range(2,6)),('mobile',y))
    eq('国家电力系统电量·统计合计',*['国家电力系统电量·'+n for n in ['风电','太阳能','水电','热电','地热','电池储能放电']],tol=.02)
    check(V['港口外贸货物吞吐量']['2024']==V['全国港口进口货物量']['2024']+V['全国港口出口货物量']['2024'],'maritime')
    check(V['铁路客运量']['2025']==66076024 and V['前十个月铁路客运量']['2026']==58543263,'rail')
    check(sum(bool(s['sha256']) for s in refs.values())==11,'input hashes')

    print(f'CHL OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()

