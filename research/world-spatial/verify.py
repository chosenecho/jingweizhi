"""Read-only source replay and file-mode browser checks. No downloads or page writes."""
import csv
import json
import sys
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright
from build import load,HERE

site,view=map(Path,sys.argv[1:])
data=load(site)
assert data==json.loads((view/'data.js').read_text('utf8').removeprefix("const GEO=")[:-1])
assert (view/'index.html').read_bytes()==(HERE/'index.html').read_bytes()
with (view/'coverage.csv').open(encoding='utf-8-sig') as f:rows=list(csv.reader(f))[1:]
assert len(rows)==249 and sum(int(r[2]) for r in rows)==194
assert sum(int(r[6]) for r in rows)==sum(int(r[7]) for r in rows)==24114
assert [sum(int(r[i]) for r in rows) for i in (8,9,10)]==[234,210,154]
assert len({r[0] for r in rows})==249
for r in rows:
    a=data['country'][r[0]]
    assert int(r[4])==len(a['wp'])
    assert list(map(int,r[11:]))==[n for cat in data['cats'] for n in a['c'].get(cat,[0,0])]
with sync_playwright() as w:
    b=w.chromium.launch()
    for width in (360,1280):
        p=b.new_page(offline=True,viewport=dict(width=width,height=800))
        p.set_default_timeout(5000)
        errors=[]
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.goto((view/'index.html').resolve().as_uri()+'?id=EGY')
        assert '埃及' in p.inner_text('#heading') and '开罗' in p.inner_text('#wp')
        assert p.locator('#country option').count()==249
        for k in ['EGY','USA','DEU','JPN','VAT','ABW']:
            p.select_option('#country',k)
            assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), k
            assert data['names'][k] in p.inner_text('#heading')
            assert p.locator('#landRows tbody tr').count()==len(data['country'][k]['land'])
            for side in (0,1):
                p.select_option('#partnerMode',str(side))
                expected=[r for r in data['trade'] if r[side]==k]
                assert p.locator('#partners tbody tr').count()==len(expected)
                if expected:
                    assert expected[0][2] in p.locator('#partners tbody tr').first.inner_text()
            for url in p.locator('#layers a').evaluate_all('links=>links.map(a=>a.href)'):
                u=urlparse(url)
                q=parse_qs(u.query)
                assert q['country']==[k] and q['layers'][0] in data['country'][k]['c']
                if k=='EGY' and q['layers']==['港口'] and width==1280:
                    route=(site.resolve()/'index.html').as_uri()+'?'+u.query+'#'+u.fragment
                    if site.resolve()==(view.parent/'site').resolve():assert route==url
                    p.goto(route)
                    p.wait_for_function('document.querySelector("#facilityCountry")?.value==="EGY"')
                    assert parse_qs(urlparse(p.url).query)['layers']==['港口']
                    p.go_back()
                    assert p.input_value('#country')==k
        assert not errors, errors
        p.close()
    b.close()
print('PASS',data['shards'],'shards, 249 entities, 24114 exports, 598 land records, offline Chromium 360 and 1280')
