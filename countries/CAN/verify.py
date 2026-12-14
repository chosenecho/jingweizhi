"""Check the Canadian release without network access, caches or external packages."""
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
    check(data['id']=='CAN' and len(data['cases'])==3,'chapter')
    check([s['domain'] for s in data['sections']]==list(range(1,16)),'analysis')
    check(set(s['domain'] for s in data['series'])==set(range(1,16)),'coverage')
    refs={s['id']:s for s in data['sources']}
    check(len(refs)==len(data['sources'])==31,'source count')
    for k,s in refs.items():
        check(s['title'] and s['org'] and s['terms'] and s['released'] and s['url'].startswith('https://'),k)
        if k not in ('aid2021','aid2022','port'):
            check(re.fullmatch('[a-f0-9]{64}',s['sha256']),k)
        if s['org']=='Statistics Canada':
            check('This does not constitute an endorsement by Statistics Canada' in s['terms'],k)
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
        if name.startswith(('前十个月','前三季度')):
            check(set(vals)=={'2025','2026'},name)
        if s['source'].startswith('sc'):
            check(re.search(r'v\d+',s['locator']),name)
        complete+=years<=vals.keys()
        latest+='2026' in vals
        points+=len(vals)
    check(used==refs.keys(),used^refs.keys())
    check((len(V),complete,latest,points)==(178,150,43,848),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))
    eq('年中人口','0至14岁人口','15至64岁人口','65岁及以上人口')
    for p in ('','前三季度'):
        eq(p+'铁路月报货运总量',p+'铁路非联运装载量',p+'铁路联运装载量',p+'铁路跨境接入货量')
    eq('登记道路机动车总量','登记轻型机动车','登记中型机动车','登记重型机动车','登记巴士','登记摩托车和轻便摩托车')
    eq('机场旅客吞吐量','机场登机旅客量','机场下机旅客量')
    eq('机场货物吞吐量','机场装货量','机场卸货量',tol=.11)
    for k in ('旅客','货物'):
        eq('机场'+k+'吞吐量',*['机场'+a+k+'吞吐量' for a in ('国内','加美跨境','其他国际')],tol=.11)
    eq('热力发电总量','核能发电量','可燃燃料发电量')
    eq('联邦政府收入','联邦政府净营运余额','联邦政府费用',tol=1)
    for f in ['出口','进口']:
        eq('现价商品及服务'+f,'现价商品'+f,'现价服务'+f)
    for n in ('小麦','大麦','油菜籽','籽粒玉米','扁豆','大豆'):
        for y,val in V[n+'产量'].items():
            computed=val*1000/V[n+'收获面积'][y]
            if n=='小麦' and y=='2022':
                check(V[n+'单产'][y]==3448 and round(computed,1)==3449.6,'wheat 2022 published difference')
            else:
                check(abs(computed-V[n+'单产'][y])<0.6,(n,y,computed))
    check('2025' not in V['加拿大港务局货物吞吐量'] and '2025' not in V['铁路付费旅客量'],'annual cutoffs')
    check(V['铁路月报货运总量']['2025']==376573062 and V['前三季度铁路月报货运总量']['2026']==287995575,'rail')
    check(V['加拿大一般政府国防职能费用']['2025']==31212,'COFOG')
    check(V['加拿大全国林火过火面积']['2023']==147926,'wildfire')
    print(f'CAN OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()
