"""Lazy directory regressions under HTTP and file URLs, including full CSV parity."""
import os
import csv
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from playwright.sync_api import sync_playwright, expect
from src.jingweizhi.pipeline.verify import parse_js as parse


def run(root):
    root = Path(root).resolve()
    data = parse(root/'directory-data.js')
    index = parse(root/'directory-index.js')
    allrows = data['records']
    assert sum(c['count'] for c in index['chunks']) == len(allrows)
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *args): pass
    server = ThreadingHTTPServer(('127.0.0.1',0), partial(Handler,directory=str(root)))
    thread = threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None)
            for offline,base in [(True,root.as_uri()+'/'),(False,f'http://127.0.0.1:{server.server_port}/')]:
                context=browser.new_context(offline=offline)
                page=context.new_page();requested=[]
                page.on('request',lambda request:requested.append(request.url.split('/')[-1]))
                page.goto(base+'directory.html?id=PRT&kind=军事基地')
                expect(page.locator('#dirCount')).not_to_contain_text('正在加载')
                expect(page.locator('#dirResults tbody tr')).not_to_have_count(0)
                assert 'directory-data.js' not in requested
                loaded=[name for name in requested if name.startswith('directory-country-')]
                expected={c['file'] for c in index['chunks'] if 'PRT' in c['countries']}
                assert set(loaded)==expected,(loaded,expected)
                bytes_loaded=sum((root/name).stat().st_size for name in loaded)
                assert bytes_loaded < (root/'directory-data.js').stat().st_size/4
                expected_records=[r for r in allrows if r['category']=='军事基地' and 'PRT' in (r['host'],r['user'])]
                expected_supp=[r for r in data['supplement'] if r[0]=='军事基地' and 'PRT' in (r[2],r[7] if len(r)>7 else None)]
                with page.expect_download() as dl:page.click('#dirSave')
                rows=list(csv.DictReader(dl.value.path().open(encoding='utf-8-sig')))
                assert len(rows)==len(expected_records)+len(expected_supp)
                assert sorted(r['名称'] for r in rows)==sorted([r['name'] for r in expected_records]+[r[1] for r in expected_supp])
                # All-data view must load every shard and export everything, not just the current page.
                page.click('#dirClear');expect(page.locator('#dirCount')).to_contain_text(str(len(allrows)+len(data['supplement'])))
                with page.expect_download() as dl:page.click('#dirSave')
                assert len(list(csv.DictReader(dl.value.path().open(encoding='utf-8-sig'))))==len(allrows)+len(data['supplement'])
                print(('offline' if offline else 'HTTP')+f' lazy country loads {len(loaded)} shards / {bytes_loaded} bytes; country/full CSV parity PASS',flush=True)
                context.close()
            # Real request failure, then retry the same URL after removing the failure route.
            context=browser.new_context();page=context.new_page()
            page.route('**/directory-country-PRT.js',lambda route:route.abort())
            page.goto(f'http://127.0.0.1:{server.server_port}/directory.html?id=PRT')
            expect(page.locator('#dirRetry')).to_be_visible();expect(page.locator('#dirSave')).to_be_disabled()
            page.unroute('**/directory-country-PRT.js');page.click('#dirRetry')
            expect(page.locator('#dirCount')).not_to_contain_text('加载失败')
            expect(page.locator('#dirResults tbody tr')).not_to_have_count(0)
            context.close();browser.close()
            print('HTTP failed shard and retry PASS')
    finally:
        server.shutdown();thread.join();server.server_close()

if __name__=='__main__': run(sys.argv[1])
