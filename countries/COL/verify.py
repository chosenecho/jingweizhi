"""Check the COL release without network access, caches or external packages."""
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
    check(data['id']=='COL' and len(data['cases'])==3,'chapter')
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
    check((len(V),complete,latest,points)==(153,126,70,759),'release size')
    def eq(total,*parts,tol=0):
        for y,n in V[total].items():
            x=sum(V[a][y] for a in parts)
            check(abs(n-x)<=tol,(total,y,x,n))



    eq('全国人口','市镇行政中心人口','其他聚落及分散乡村人口')
    eq('一般政府总支出',*[s['name'] for s in data['series'] if s['source']=='cofog' and s['name']!='一般政府总支出'])
    eq('材料直接投入量','国内材料提取量','材料进口量',tol=.00012)
    eq('国内材料消费量','国内材料提取量','材料实物贸易差额',tol=.00012)
    for n in ('月均登记车辆','月均运营车辆','客运量'):
        eq('第三季度城市公共交通'+n,'第三季度传统公交'+n,'第三季度综合公交、地铁及缆车'+n,tol=.0011)
    for name in V:
        if name.startswith(('前三季度','前十个月')):
            for y,v in V[name[4:]].items():check(v>=V[name][y],(name,y))
    check(V['民航起讫点客运量']['2025']==V['民航起讫点客运量·国内']['2025']+V['民航起讫点客运量·国际']['2025'],'aviation')
    check(V['货物合计出口额']['2025']==50201.499 and V['前十个月货物合计出口额']['2026']==47420.008,'trade')
    check(sum(bool(s['sha256']) for s in refs.values())==14,'input hashes')

    print(f'COL OK | 15 domains, {len(refs)} sources, {len(V)} series, {complete} complete 2021-25, {latest} through 2026, {points} data points, 3 cases')

if __name__=='__main__':
    main()

