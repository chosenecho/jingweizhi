"""Check the KEN release without network access, caches or external packages."""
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
    check(data['id']=='KEN' and len(data['cases'])==3,'chapter')
    check([s['domain'] for s in data['sections']]==list(range(1,16)),'analysis')
    check(set(s['domain'] for s in data['series'])==set(range(1,16)),'coverage')
    refs={s['id']:s for s in data['sources']}
    check(len(refs)==len(data['sources'])==15,'source count')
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
    check((len(V),complete,latest,points)==(158,134,32,726),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))



    eq('市场价格实际国内生产总值','经济活动增加值合计','生产税减补贴',tol=1)
    eq('制造业实际增加值','食品饮料烟草制造实际增加值','其他制造与维修安装实际增加值',tol=1)
    eq('国家政府收入','国家政府费用','国家政府运营余额',tol=.02)
    eq('国家政府职能支出合计','国家政府费用','国家政府非金融资产取得额',tol=.02)
    eq('持证取水量合计','持证地表水取水量','持证地下水取水量',tol=.01)
    eq('发电与进口总量','水力发电量','燃油发电量','地热发电量','热电联产发电量','风力发电量','太阳能发电量','电力进口量',tol=.004)
    eq('道路事故伤亡人数','道路事故死亡人数','道路事故重伤人数','道路事故轻伤人数')
    eq('车辆新增登记合计','新登记机动车（不含摩托）','摩托及三轮车登记合计')
    eq('摩托及三轮车登记合计','新登记摩托与轻便摩托','新登记三轮车')
    eq('商业航空货物总量','商业航空卸载货物','商业航空装载货物',tol=.001)
    eq('互联网订阅合计','无线互联网订阅','有线互联网订阅')
    eq('货物贸易总额（前三季度）','货物出口总额（前三季度）','货物进口总额（前三季度）',tol=.04)
    eq('货物出口总额（前三季度）','本国产品出口额（前三季度）','再出口额（前三季度）',tol=.04)
    eq('饥饿安全网受益家庭总数','饥饿安全网女性代领家庭','饥饿安全网男性代领家庭')
    for y,n in V['水泥产量'].items():
        check(abs(n+V['水泥进口量'][y]-V['水泥出口量'][y]-V['水泥消费和库存合计'][y])<=.003,y)
    check(V['本批抗旱补助覆盖家庭']['2025']*V['本批抗旱补助每户月额']['2025']==V['本批抗旱补助拨付总额']['2025'],'HSNP')
    check(V['出生登记人数']['2025']==588338+556492+17,'registered births')
    check(V['标准轨铁路客运量（前三季度）']['2026']==2059057,'rail')

    print(f'KEN OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()

