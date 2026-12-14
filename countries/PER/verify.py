"""Check the PER release without network access, caches or external packages."""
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
    check(data['id']=='PER' and len(data['cases'])==3,'chapter')
    check([s['domain'] for s in data['sections']]==list(range(1,16)),'analysis')
    check(set(s['domain'] for s in data['series'])==set(range(1,16)),'coverage')
    refs={s['id']:s for s in data['sources']}
    check(len(refs)==len(data['sources'])==29,'source count')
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
    check((len(V),complete,latest,points)==(174,120,53,792),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))



    eq('年中推计总人口','年中推计男性人口','年中推计女性人口')
    eq('年中推计总人口','年中推计0至14岁人口','年中推计15至64岁人口','年中推计65岁及以上人口')
    eq('普查总人口','普查实际登记人口','普查漏登估计人口')
    eq('经常项目差额','货物贸易差额','服务贸易差额','初次收入净额','二次收入净额',tol=.004)
    eq('民航旅客吞吐量合计','民航旅客吞吐量国内航班','民航旅客吞吐量国际航班',tol=.0001)
    for suffix in ('','（上半年）'):
        def tie(t,*components,tol=0):
            eq(t+suffix,*(a+suffix for a in components),tol=tol)
        tie('车辆首次登记总数','轻型车首次登记','重型车首次登记','二三轮车首次登记')
        tie('重型车首次登记','货车首次登记','小巴及客车首次登记','牵引车首次登记')
        tie('二三轮车首次登记','两轮摩托车首次登记','三轮摩托车首次登记')
        tie('总发电量','公共供电发电量','自备发电量',tol=.003)
        tie('公共供电发电量',*('公共供电'+t+'发电量' for t in ('水力','火力','风力','太阳能')),tol=.003)
        tie('自备发电量',*('自备'+t+'发电量' for t in ('水力','火力','其他')),tol=.003)
    for y,gdp in V['实际国内生产总值'].items():
        check(abs(gdp+V['货物和服务进口'][y]-sum(V[n][y] for n in ('私人最终消费','政府消费','资本形成总额','货物和服务出口')))<=2,y)
    for n in V:
        if n.endswith('（上半年）'):
            for y,v in V[n].items():
                if y in V[n[:-5]]: check(0<=v<=V[n[:-5]][y],(n,y))
    check(V['受监管区域铁路客运量']['2025']==3458646 and V['受监管区域铁路货运量（上半年）']['2026']==2650059,'rail')
    check(V['技术合作官方来源占比']['2024']+V['技术合作非政府来源占比']['2024']==100,'APCI')
    check(V['已开始领取应急租金补助的家庭']['2026']<=V['取得应急租金补助资格的家庭']['2026'],'rent')

    print(f'PER OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()

