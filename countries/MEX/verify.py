"""Check the Mexican release without network access, caches or external packages."""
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
    check(data['id']=='MEX' and len(data['cases'])==3,'chapter')
    check([s['domain'] for s in data['sections']]==list(range(1,16)),'analysis')
    check(set(s['domain'] for s in data['series'])==set(range(1,16)),'coverage')
    refs={s['id']:s for s in data['sources']}
    check(len(refs)==len(data['sources'])==54,'source count')
    for k,s in refs.items():
        check(s['title'] and s['org'] and s['terms'] and s['released'] and s['url'].startswith('https://'),k)
        if k not in ('an','cim','pe','fire','edu','gro','fin2022','fin2023','fin2024','fin2025'):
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
    check((len(V),complete,latest,points)==(194,131,54,732),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))


    for pre in ['全国','男性','女性','第三季度全国']:
        eq(pre+'劳动人口',pre+'就业人口',pre+'失业人口')
        eq(pre+'15岁及以上人口',pre+'劳动人口',pre+'非劳动人口')
    for pop in ['劳动人口','15岁及以上人口','就业人口','失业人口','非劳动人口']:
        eq('全国'+pop,'男性'+pop,'女性'+pop)
    for crop in ['籽粒玉米','籽粒小麦']:
        for kind in ['收获面积','产量']:
            n=crop+kind
            eq(n,'灌溉'+n,'雨养'+n,tol=.011)
    for p in ['前十个月','']:
        eq(p+'商品出口额',p+'石油类商品出口额',p+'非石油商品出口额',tol=.11)
        eq(p+'非石油商品出口额',p+'采掘产品出口额',p+'制造品出口额',p+'农牧产品出口额',tol=.11)
        eq(p+'商品进口额',p+'资本品进口额',p+'中间品进口额',p+'消费品进口额',tol=.11)
        eq(p+'商品出口额',p+'商品贸易差额',p+'商品进口额',tol=.11)
    eq('后续公报所列商品出口额','后续公报所列商品进口额','后续公报所列商品贸易差额',tol=1)
    eq('后续公报所列商品贸易差额','后续公报所列石油类商品贸易差额','后续公报所列非石油商品贸易差额',tol=1)
    for n in ['旅客量','货运量']:
        eq('定期航班'+n,'定期航班国内'+n,'定期航班国际'+n,tol=.11)
    for p in ['全国港口','前十个月港口']:
        eq(p+'货物吞吐量',p+'远洋货物吞吐量',p+'沿海内贸货物吞吐量')
    eq('前十个月港口货物吞吐量',*['前十个月港口'+k+'吞吐量' for k in ['普通杂货','集装箱货物','农业散货','矿物散货','其他液体','石油及衍生品']])
    eq('联邦公路总长','联邦收费公路里程','联邦免费公路里程',tol=.01)
    eq('农村公路总里程','农村公路砂石路面里程','农村公路土路里程','农村公路铺装里程',tol=.11)
    pre='联邦公路运输登记'
    eq(pre+'客车合计',pre+'普通客车',pre+'旅游客车')
    eq(pre+'货运车辆合计',pre+'货运动力车辆',pre+'货运拖挂车辆',pre+'工业起重车')
    for n,x in [('旅客','客运量'),('货物','净货运量')]:
        for y in years:
            implied=V['铁路'+n+'周转量'][y]*1000/V['铁路'+x][y]
            check(abs(implied-V['铁路'+n+'平均运距'][y])<.6,(y,n,implied))
    for y in years:
        area=[V['年末'+n+'面积占比'][y] for n in ('中度或更重干旱','重度或更重干旱','极端或更重干旱','特大干旱')]
        check(area==sorted(area,reverse=True) and area[-1]>=0 and sum([area[0],V['年末异常干燥面积占比'][y]])<=100,('MSM',y))
    check(V['铁路旅客周转量']['2025']==1374 and V['后续公报所列商品贸易差额']['2025']==209,'data versions')
    check(V['前三季度实际国内生产总值增速']['2026']==1.9 and V['前十个月商品贸易差额']['2026']==9552.5,'2026 YTD')
    print(f'MEX OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()
