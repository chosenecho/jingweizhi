"""Check the Brazilian release without network access, caches or external packages."""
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
    check(data['id']=='BRA' and len(data['cases'])==3,'chapter')
    check([s['domain'] for s in data['sections']]==list(range(1,16)),'analysis')
    check(set(s['domain'] for s in data['series'])==set(range(1,16)),'coverage')
    refs={s['id']:s for s in data['sources']}
    check(len(refs)==len(data['sources'])==26,'source count')
    for k,s in refs.items():
        check(s['title'] and s['org'] and s['terms'] and s['released'] and s['url'].startswith('https://'),k)
        if k not in ('pcpr','inpe','caixa','drought'):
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
    check((len(V),complete,latest,points)==(168,138,15,792),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))

    eq('全国互联网调查家庭数','城镇互联网调查家庭数','农村互联网调查家庭数',tol=1)
    eq('民航付费货物运输量（合计）','民航付费货物运输量（国内）','民航付费货物运输量（国际）',tol=1)
    eq('交通运输用能',*[m+'运输用能' for m in ('公路','水路','航空','铁路')],tol=1)
    eq('联邦公路里程','联邦公路已铺装里程','联邦公路未铺装里程',tol=1)
    check(V['联邦公路里程']=={'2025':74818},'federal network rounding')
    for y in years:
        shares=sum(V['铁路'+s+'占比'][y] for s in ('农产品散货','铁矿石货量','其他货物'))
        check(abs(100-shares)<0.11,(y,shares))
        for n in ('稻谷','咖啡豆','甘蔗','菜豆','玉米','大豆','小麦'):
            calc=V[n+'产量'][y]*1000/V[n+'收获面积'][y]
            check(abs(calc-V[n+'单产'][y])<=0.5,(y,n,calc))
    for y,n in V['一般政府国防职能支出'].items():
        pct=n/V['一般政府总支出'][y]*V['一般政府总支出占GDP比重'][y]
        check(abs(pct-V['一般政府国防职能支出占GDP比重'][y])<.001,('COFOG',y))
    check('2025' not in V['一般政府国防职能支出'],'COFOG cutoff')
    check(V['铁路货物周转量']['2025']==408.2 and V['法定亚马孙地区年度毁林面积']['2025']==5731,'key points')
    check(V['前三季度实际国内生产总值增速']['2026']==1.9 and V['前十一个月居民消费价格涨幅']['2026']==4.47,'2026 YTD')
    print(f'BRA OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()
