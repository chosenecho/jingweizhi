"""Check the ARG release without network access, caches or external packages."""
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
    check(data['id']=='ARG' and len(data['cases'])==3,'chapter')
    check([s['domain'] for s in data['sections']]==list(range(1,16)),'analysis')
    check(set(s['domain'] for s in data['series'])==set(range(1,16)),'coverage')
    refs={s['id']:s for s in data['sources']}
    check(len(refs)==len(data['sources'])==33,'source count')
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
    check((len(V),complete,latest,points)==(110,72,65,485),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))



    eq('年中人口','年中男性人口','年中女性人口')
    eq('年中人口','0 至 14 岁人口','15 至 64 岁人口','65 岁及以上人口')
    eq('固定互联网接入合计','固定宽带接入数','拨号上网接入数')
    eq('国防及安全服务合并预算','国防及安全服务经常预算','国防及安全服务资本预算')
    for prefix in ['货物','前九个月货物','前九个月与南方共同市场货物']:
        for y,v in V[prefix+'贸易差额'].items():
            check(abs(v-V[prefix+'出口额'][y]+V[prefix+'进口额'][y])<=1,(y,prefix))
    for y in ('2024','2025'):
        check(V['全国机场旅客吞吐量·总计'][y]==V['全国机场旅客吞吐量·国内'][y]+V['全国机场旅客吞吐量·国际'][y],y)
    check(V['能源贸易顺差']['2024']==V['燃料及能源出口额']['2024']-V['燃料及润滑油进口额']['2024'],'energy')
    check(abs(sum(V['全国港口装船量·'+k]['2025'] for k in ['谷物和油籽','植物油','加工副产品'])-V['全国港口装船量·三类农产品合计']['2025'])<.001,'ships')
    for name in [s['name'] for s in data['series'] if s['domain']==3 and not s['name'].startswith('前十个月')]:
        for y,v in V[name].items():
            check(V['前十个月'+name][y]<=v,(name,y))
    check(V['铁路货运量']['2025']==21286329.412 and V['前十个月铁路货运量']['2026']==18658004.239,'freight')
    check(sum(bool(s['sha256']) for s in refs.values())==17,'input hashes')

    print(f'ARG OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()

