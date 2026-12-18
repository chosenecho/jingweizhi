"""Extract civilian map coverage, regional land uses, WorldPop, and reported exports."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
import argparse, csv, hashlib, json, shutil

HERE=Path(__file__).resolve().parent
CATS={
'城市':['人口','ROR 登记资料中的城市中心，非完整城市名录'],
'城区':['人口','Natural Earth 概略建成区面，非城市行政边界'],
'地区经济':['经济','日本都道府县人均收入，2021 年'],
'金融机构':['经济','名录覆盖有限，不能推算金融业规模'],
'工业区':['工业','仅纽约制造业规划分区，非工厂名录'],
'科技产业统计':['科技','Eurostat 高技术产业就业地区统计，2025 年'],
'科研组织':['科技','登记组织，多为城市级位置，非精确地址'],
'能源设施':['能源资源','WRI 历史电厂库，2022 年起停止维护'],
'农业产区播种延面积':['农业','日本 2024 年都道府县统计，非地块边界'],
'港口':['基础设施','港口目录对象，数量不能衡量吞吐量'],
'机场':['基础设施','机场目录对象，数量不能衡量运力'],
'铁路区段':['基础设施','按制图分段计数，不代表线路总数或里程'],
'数字通信统计':['基础设施','Eurostat 家庭联网率地区统计，2025 年'],
'土地利用统计':['多领域','Eurostat 地区土地统计，2022 年，无地块边界']}
USES={'U110':'农业','U220':'工业和制造','U210':'能源生产'}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def load(site):
    manifest=(site/'SHA256SUMS.txt').read_bytes()
    assert sha(manifest)=='b3753efbe09a36a92f6dd77efe7704c2bd87a5b69290b267353ead7fdc86d4b2'
    hashes={n:h for h,n in (line.split('  ',1) for line in manifest.decode().splitlines())}
    def get(n,split='='):
        raw=(site/n).read_bytes()
        assert sha(raw)==hashes[n],n
        return json.loads(raw.decode().split(split,1)[1].strip().removesuffix(';'))
    idx=get('map-platform-index.js')
    districts=get('district-data.js')
    names={k:v[0] for k,v in get('nations.js')['ent'].items()}
    ranked=get('strength-data.js')['countries']
    assert len(names)==249 and len(ranked)==194
    country={k:dict(c={},wp=[],districts=0,official=[],land=[]) for k in names}
    for i in districts['items']:
        a=country[i['entity']]
        a['districts']+=1
        value=districts['wp'].get(i['uid'],{}).get('2025')
        if value is not None:a['wp'].append([i['zh'] or i['name_en'] or i['uid'],value])
    for k,a in country.items():
        a['wp'].sort(key=lambda row:-row[1])
        receipt=districts['coverage'].get(k,{}).get('2025')
        if receipt:
            a['grid']=receipt[4]
            a['wpSource']=districts['sources'][receipt[0]]
        a['official']=sorted(set(i['year'] for i in districts['official'].get(k,[])))
    selected=[c for c in idx['chunks'] if c['categories'][0] in CATS]
    def read(c):
        assert len(c['countries'])==len(c['categories'])==1
        k,kind=c['countries'][0],c['categories'][0]
        assert c['sha256']==hashes[c['file']]
        items=get(c['file'],']=')
        assert len(items)==c['count'] and all(i['country']==k and i['category']==kind for i in items)
        located=sum(i.get('coordinates') is not None for i in items)
        land=[]
        if kind=='土地利用统计':
            for i in items:
                props=i['properties']
                for code,name in USES.items():
                    if code in props['用途面积']:
                        assert props['用途名称'][code]==name and props['单位']=='km²'
                        value,status=props['用途面积'][code]
                        assert isinstance(value,(float,int)) and value>=0
                        land.append([code,props['地区代码'],i['name'].split(' · ')[0],value,status])
        return k,kind,len(items),located,land
    with ThreadPoolExecutor(6) as pool:
        for k,kind,total,located,land in pool.map(read,selected):
            a=country[k]
            stats=a['c'].setdefault(kind,[0,0])
            stats[0]+=total
            stats[1]+=located
            a['land'].extend(land)
    coverage={}
    for kind in CATS:
        source=next(i for i in idx['categories'] if i['id']==kind)
        allrows=[a['c'][kind] for a in country.values() if kind in a['c']]
        assert [sum(i[j] for i in allrows) for j in [0,1]]==[source['objects'],source['located']],kind
        coverage[kind]=dict(objects=source['objects'],located=source['located'],entities=len(allrows),
                            countries=sum(kind in country[k]['c'] for k in ranked),
                            locatedCountries=sum(country[k]['c'].get(kind,[0,0])[1]>0 for k in ranked))
    trade=[]
    for r in idx['relations']:
        if r['type']!='货物出口':continue
        assert r['date']=='2025' and r['unit']=='USD' and r['source_id']=='topic:exports'
        assert r['country'] in names and r['host'] in names and Decimal(r['value'])>0
        trade.append([r[k] for k in ('country','host','value','status')])
    assert len(set(tuple(r[:2]) for r in trade))==len(trade)==24114
    trade.sort(key=lambda r:-Decimal(r[2]))
    return dict(names=names,ranked=ranked,country=country,trade=trade,cats=CATS,uses=USES,
                coverage=coverage,imf=idx['relation_sources']['topic:exports'],
                eurostat=idx['topicSources']['landuse'],manifest=sha(manifest),shards=len(selected))

def write(data,out):
    out.mkdir(parents=True,exist_ok=True)
    (out/'data.js').write_text('const GEO='+json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)+';',encoding='utf8')
    with (out/'coverage.csv').open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['代码','名称','排名国家','行政区数','2025格网人口有值区','有官方人口的年份','货物出口有值目的地','报告向其出口的经济体数',*['土地统计区数_'+s for s in USES.values()],*[k+s for k in CATS for s in ('_对象','_可定位')]])
        outgoing=defaultdict(int);incoming=defaultdict(int)
        for a,b,*_ in data['trade']:outgoing[a]+=1;incoming[b]+=1
        for k,r in data['country'].items():
            w.writerow([k,data['names'][k],int(k in data['ranked']),r['districts'],len(r['wp']),' / '.join(map(str,r['official'])),outgoing[k],incoming[k],*[sum(i[0]==code for i in r['land']) for code in USES],*[n for cat in CATS for n in r['c'].get(cat,[0,0])]])
    if (HERE/'index.html').exists():shutil.copyfile(HERE/'index.html',out/'index.html')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('site',type=Path);p.add_argument('out',type=Path)
    args=p.parse_args()
    data=load(args.site)
    write(data,args.out)
    print(data['shards'],data['coverage'])
