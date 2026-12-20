"""Offline atlas construction. Source ingestion belongs to World Library."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from src.jingweizhi.pipeline.library_import import build
from src.jingweizhi.pipeline.verify import check
from src.jingweizhi.common.preview import PreviewHandler

ROOT=Path(__file__).resolve().parent
MAP_BROWSERS = ('map_platform_browser.py','map_online_browser.py','globe_facilities_browser.py',
                'map_extra_directory_browser.py','map_raster_observation_browser.py',
                'map_geometry_browser.py','map_layers_browser.py','map_population_browser.py',
                'map_views_browser.py','map_topics_browser.py','map_night_browser.py','map_v13_browser.py')

def run(cwd,*args):
    env=dict(os.environ,PYTHONPATH=os.pathsep.join([str(ROOT),str(ROOT/'.deps')]),
             PYTHONDONTWRITEBYTECODE='1',JING_OFFLINE='1')
    subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],cwd=cwd,env=env,check=True)

def browser(site):
    for name in ('test_frontend_fixes.py','test_strength_browser.py','test_country_frontend.py',
                 'test_directory_integration.py','test_remote_sensing_browser.py',
                 'tests/integration/directory_loading_browser.py','tests/integration/urban_browser.py',
                 'tests/integration/home_browser.py','tests/integration/profile_m4.py',
                 'tests/integration/compare_m4.py'):
        run(ROOT,name,site)
    for name in MAP_BROWSERS:run(ROOT,'tests/integration/'+name,site)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    cmds=parser.add_subparsers(dest='action',required=True)
    p=cmds.add_parser('build',aliases=['from-library'],
                      help='Build from an explicit pinned package')
    p.add_argument('--package',type=Path)
    p.add_argument('--sha256')
    p.add_argument('--output',type=Path,required=True)
    p=cmds.add_parser('check')
    p.add_argument('site',type=Path)
    p.add_argument('--browser',action='store_true')
    p=cmds.add_parser('serve')
    p.add_argument('site',type=Path)
    p.add_argument('--port',type=int,default=8765)
    p=cmds.add_parser('test')
    p.add_argument('--site',type=Path)
    p.add_argument('--browser',action='store_true')
    p.add_argument('--node',action='store_true')
    p.add_argument('--executable',type=Path)
    args=parser.parse_args()
    if args.action in ('build','from-library'):
        if not (args.package and args.sha256):
            parser.error('Provide --package and --sha256 together')
        build(args.package,args.output,args.sha256.lower())
        print('Built',args.output)
        return
    if args.action=='serve':
        from functools import partial
        from http.server import ThreadingHTTPServer
        if not (args.site/'index.html').is_file():parser.error('Missing index.html')
        with ThreadingHTTPServer(('127.0.0.1',args.port),partial(PreviewHandler,directory=str(args.site.resolve()))) as server:
            print('http://127.0.0.1:'+str(server.server_port),flush=True)
            server.serve_forever()
        return
    if args.action=='test':
        if args.executable:os.environ['MAP_BROWSER_EXECUTABLE']=str(args.executable.resolve())
        run(ROOT,'-m','unittest','discover','-s','tests/unit')
        if args.node:subprocess.run(['node','--test',*map(str,sorted((ROOT/'tests').glob('*.test.cjs')))],cwd=ROOT,check=True)
    if args.site:check(args.site.resolve())
    if args.browser:
        if not args.site:parser.error('Browser tests require --site')
        browser(args.site.resolve())

if __name__=='__main__':main()
