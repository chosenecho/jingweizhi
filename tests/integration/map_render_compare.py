"""Replay identical full-site scenes using shipping Canvas and WebGL2 anchor layers."""
import argparse
import base64
import hashlib
import json
import os
import platform
import sys
import time
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.jingweizhi.common.preview import PreviewHandler

# The same D3 projection, vectors, terrain, labels, hit list and UI run in both
# pages. Only raw anchor rasterization changes. No external scripts or assets.
WEBGL = r"""
function makeGL(){
 const canvas=document.createElement('canvas');
 const gl=canvas.getContext('webgl2',{preserveDrawingBuffer:true,antialias:false});
 if(!gl)throw Error('WebGL2 unavailable');
 const ext=gl.getExtension('WEBGL_debug_renderer_info');
 window.renderer=gl.getParameter(ext?ext.UNMASKED_RENDERER_WEBGL:gl.RENDERER);
 const program=gl.createProgram();
 function attach(type,src){
  const shader=gl.createShader(type);gl.shaderSource(shader,src);gl.compileShader(shader);
  if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader));
  gl.attachShader(program,shader);
 }
 attach(gl.VERTEX_SHADER,`#version 300 es
  layout(location=0) in vec3 point;
  uniform vec2 size;
  uniform float radius;
  out vec2 local;
  out float opacity;
  void main(){
    vec2 corner=vec2(gl_VertexID%2,gl_VertexID/2)*2.-1.;
    local=corner*(radius+1.);
    opacity=point.z;
    gl_Position=vec4(((point.xy+local)/size*2.-1.)*vec2(1.,-1.),0.,1.);
  }`);
 attach(gl.FRAGMENT_SHADER,`#version 300 es
  precision highp float;
  in vec2 local;
  in float opacity;
  uniform float radius;
  out vec4 rgba;
  void main(){
    float coverage=0.;
    for(int k=0;k<8;k++){
      float y=local.y+(float(k)+.5)/8.-.5;
      float dx=sqrt(max(0.,radius*radius-y*y));
      coverage+=max(0.,min(local.x+.5,dx)-max(local.x-.5,-dx));
    }
    float a=coverage*opacity/8.;
    rgba=vec4(vec3(35.,137.,218.)/255.*a,a);
  }`);
 gl.linkProgram(program);
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
 gl.useProgram(program);
 const buffer=gl.createBuffer();
 gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
 gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0);gl.enableVertexAttribArray(0);gl.vertexAttribDivisor(0,1);
 gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
 return (w,h,points,radius)=>{
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
  gl.viewport(0,0,w,h);gl.clear(gl.COLOR_BUFFER_BIT);
  gl.uniform2f(gl.getUniformLocation(program,'size'),w,h);
  gl.uniform1f(gl.getUniformLocation(program,'radius'),radius);
  const packed=new Float32Array(points.length*3);
  for(let i=0;i<points.length;i++)packed.set(points[i],3*i);
  gl.bufferData(gl.ARRAY_BUFFER,packed,gl.DYNAMIC_DRAW);
  gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,points.length);
  if(gl.isContextLost()||gl.getError()!==gl.NO_ERROR)throw Error('GPU draw failed');
  return canvas;
 };
}
"""

INSTRUMENT = r"""
function makeNative(){
 const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
 return (w,h,points,radius)=>{
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
  ctx.clearRect(0,0,w,h);ctx.fillStyle='#2389da';
  for(const [x,y,a] of points){
   ctx.globalAlpha=a;ctx.beginPath();ctx.arc(x,y,radius,0,Math.PI*2);ctx.fill();
  }
  return canvas;
 };
}
let symbols;
Object.defineProperty(window,'MapSymbols',{
 get:()=>symbols,
 set(api){
  symbols=api;
  const factory=CHOOSE_FACTORY;
  api.makeLayer=()=>{
   const render=factory();
   return (w,h,points,radius)=>{
    window.anchorsDrawn=points;
    return window.anchorCanvas=render(w,h,points,radius);
   };
  };
 }
});
"""

CAPTURE = r"""async ([center,zoom,iso,projectionName])=>{
 const t0=performance.now();
 scene.id=iso;
 MapPlatformMap.setView({center,zoom,projection:projectionName});
 const deadline=t0+30000;
 while(!relief||tasks.size||queued){
   if(performance.now()>deadline)throw Error('terrain not ready');
   await new Promise(r=>requestAnimationFrame(r));
 }
 await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
 const ms=performance.now()-t0;
 const texts=[],original=context.fillText,oldStroke=context.stroke,oldImage=context.drawImage;
 let roads=0,rails=0,raster=0,gridLines=0;
 context.stroke=function(path){
   if(this.strokeStyle==='#ffc45b')roads++;
   if(this.strokeStyle==='#ec5c51')rails++;
   if(path===grid)gridLines++;
   return oldStroke.apply(this,arguments);
 };
 context.drawImage=function(img){if(img===relief)raster++;return oldImage.apply(this,arguments)};
 context.fillText=function(text,...args){texts.push(text);original.call(this,text,...args)};
 const t1=performance.now();
 window.anchorsDrawn=[];window.anchorCanvas=null;
 draw();
 context.getImageData(0,0,1,1);
 const syncMs=performance.now()-t1;
 context.fillText=original;context.stroke=oldStroke;context.drawImage=oldImage;
 const hits=facilityState.hits;
 const picked=[],t2=performance.now();
 for(const h of hits.slice(0,64)){
   const hit=facilityHit(h.x,h.y);
   if(!hit||hit!==h)throw Error('Incorrect pick');
   picked.push(hit.members.map(o=>o.id));
 }
 const pickMs=performance.now()-t2;
 const b=MapPlatformMap.getBounds();
 const t3=performance.now();
 const ids=MapSpatial.queryBounds(facilityState.objects,b).map(row=>row.id);
 const queryMs=performance.now()-t3;
 const inverse=projection.invert(current.invert([width/2,height/2]));
 const anchors=JSON.stringify(window.anchorsDrawn);
 const sides=new Set();
 for(const {point,object} of facilityState.points){
   const x=current.applyX(point[0]),y=current.applyY(point[1]);
   if(x>=0&&x<width&&y>=0&&y<height)sides.add(Math.sign(object.coordinates[0]));
 }
 return {ms,syncMs,pickMs,queryMs,roads,rails,raster,gridLines,inverse,bounds:b,query:ids,picked,
  anchors,visible:window.anchorsDrawn.length,hits:hits.length,sides:[...sides].sort(),
  shapes:facilityState.visibleShapes.map(s=>[s.object.id,s.area]),
  chinese:texts.filter(s=>/[\u3400-\u9fff]/.test(s)),labels:texts,
  canvas:map.toDataURL(),dots:window.anchorCanvas?.toDataURL(),
  heap:performance.memory.usedJSHeapSize};
}"""

SCENES = [('tokyo', [139.76, 35.68], 'JPN', 'equirect'),
          ('berlin', [13.405, 52.52], 'DEU', 'equirect'),
          ('chengdu', [104.07, 30.67], 'JPN', 'equirect'),
          ('dateline', [179.7, -16.5], 'FJI', 'pacific')]


def digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False).encode()).hexdigest()


def capture(page, folder, prefix):
    records = []
    for name, center, iso, projection in SCENES:
        for zoom in [12, 48, 256]:
            record = page.evaluate(CAPTURE, [center, zoom, iso, projection])
            record.update(scene=name, zoom=zoom, center=center)
            for key in ['query', 'picked', 'anchors', 'shapes', 'labels']:
                values = record.pop(key)
                if key == 'shapes':
                    record['areas'] = sum(area for _, area in values)
                    record['lines'] = len(values)-record['areas']
                if key != 'anchors':
                    record[key+'Count'] = len(values)
                record[key+'SHA256'] = digest(values)
            for key in ['canvas', 'dots']:
                data = record.pop(key)
                if data:
                    filename = f'{prefix}-{name}-{zoom}-{key}.png'
                    (folder / filename).write_bytes(base64.b64decode(data.split(',')[1]))
                    record[key] = filename
            records.append(record)
    return records


def measure(browser, base, offline, mobile, variant, layers, folder):
    prefix = f"{'file' if offline else 'http'}-{'mobile' if mobile else 'desktop'}-{variant}"
    print(prefix, flush=True)
    context = browser.new_context(offline=offline, is_mobile=mobile, has_touch=mobile, device_scale_factor=1,
                                  viewport={'width': 390 if mobile else 1440, 'height': 844 if mobile else 900})
    try:
        page = context.new_page()
        factory = {'native': 'makeNative', 'gl': 'makeGL', 'cpu': 'api.makeLayer'}[variant]
        page.add_init_script(WEBGL + INSTRUMENT.replace('CHOOSE_FACTORY', factory))
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('requestfailed', lambda r: errors.append(r.url))
        params = {'layers': layers, 'baseLayers': 'metric,labels,relief,roads,railroads', 'mapAnchors': 1,
                  'mapCenter': '139.76,35.68', 'mapZoom': 12, 'mapProjection': 'equirect', 'id': 'JPN'}
        start = time.perf_counter()
        page.goto(base+'index.html?'+urlencode(params), wait_until='domcontentloaded', timeout=120000)
        page.wait_for_function("""() => document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')
           && !!window.anchorCanvas && !!relief && !!layers.roads && !!layers.railroads && !tasks.size && !queued""",
                               timeout=120000)
        page.evaluate('() => new Promise(r => requestAnimationFrame(()=>requestAnimationFrame(r)))')
        elapsed = (time.perf_counter()-start)*1000
        result = page.evaluate("""() => ({
          renderer:window.renderer||'Canvas2D',loadedChunks:Object.keys(MAP_PLATFORM_CHUNKS).length,
          objects:facilityState.objects.length,heap:performance.memory.usedJSHeapSize,
          fcp:performance.getEntriesByName('first-contentful-paint')[0]?.startTime,
          vectors:[layers.roads.paths.length,layers.railroads.paths.length,paths.length],
          terrain:[relief.width,relief.height],width:map.width,height:map.height})""")
        result.update(offline=offline, mobile=mobile, variant=variant, completeMs=elapsed, errors=errors)
        result['scenes'] = capture(page, folder, prefix)
        t = time.perf_counter()
        page.locator('#facilityCountry').select_option('JPN')
        page.wait_for_function("""() => document.querySelector('#facilityStatus').textContent.includes('个筛选结果')
                               && facilityState.objects.every(o=>o.country==='JPN') && !queued""")
        result['filterMs'] = (time.perf_counter()-t)*1000
        result['filterCount'] = page.evaluate('facilityState.objects.length')
        return result
    finally:
        context.close()

class QuietHandler(PreviewHandler):
    def log_message(self, *args):
        pass


def run(site, output):
    root = site.resolve()
    index_file = root / 'map-platform-index.js'
    index = json.loads(index_file.read_text('utf8').split('=', 1)[1].rstrip(';\n'))
    layers = ','.join(c['id'] for c in index['categories'])
    folder = output.with_suffix('.images')
    folder.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(root)))
    Thread(target=server.serve_forever, daemon=True).start()
    report = {'site': str(root), 'httpProtocol': QuietHandler.protocol_version,
              'machine': platform.platform(), 'processor': platform.processor(),
              'indexSHA256': hashlib.sha256(index_file.read_bytes()).hexdigest(),
              'layers': layers, 'chunks': len(index['chunks']), 'runs': [], 'pass': False}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None,
                                         args=['--enable-precise-memory-info'])
            report['browser'] = browser.version
            for offline in [False, True]:
                base = root.as_uri()+'/' if offline else f'http://127.0.0.1:{server.server_port}/'
                for mobile in [False, True]:
                    for variant in ['native', 'cpu', 'gl']:
                        item = measure(browser, base, offline, mobile, variant, layers, folder)
                        report['runs'].append(item)
                        output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    return report


def pixel_error(folder, reference, candidate):
    """Compare the complete map and the isolated dot coverage, including edges."""
    def read(item, key):
        with Image.open(folder / item[key]) as image:
            return image.convert('RGBA')

    diff = ImageChops.difference(read(reference, 'canvas'), read(candidate, 'canvas'))
    mean = ImageStat.Stat(diff).mean
    relative = 0
    if reference['visible']:
        a = read(reference, 'dots').getchannel('A')
        b = read(candidate, 'dots').getchannel('A')
        mass = ImageStat.Stat(a).sum[0]
        if not mass or not ImageStat.Stat(b).sum[0]:
            raise ValueError('Blank anchor layer')
        relative = ImageStat.Stat(ImageChops.difference(a, b)).sum[0]/mass
    return {'meanAbsoluteRGBA': mean, 'relativeAlphaError': relative}


def validate(report, folder):
    failures = []

    def check(ok, message):
        if not ok:
            failures.append(message)

    matrix = [(o, m, v) for o in [False, True] for m in [False, True] for v in ['native', 'cpu', 'gl']]
    runs = report['runs']
    check([(r['offline'], r['mobile'], r['variant']) for r in runs] == matrix, 'incomplete matrix')
    for i, run in enumerate(runs):
        key = f"{i}/{run['variant']}"
        ref = runs[i-i % 3]
        check(not run['errors'], key+' script or resource error')
        check(run['loadedChunks'] == report['chunks'] and run['objects'] == runs[0]['objects'] > 0,
              key+' missing chunks or records')
        check(run['filterCount'] == runs[0]['filterCount'] > 0, key+' country filter mismatch')
        check(all(run['vectors']) and all(run['terrain']), key+' missing base data')
        check(0 < run['fcp'] <= 5000 and run['completeMs'] <= 15000 and run['filterMs'] <= 2000 and
              0 < run['heap'] <= 768*1024**2, key+' homepage budget')
        check([(s['scene'], s['zoom']) for s in run['scenes']] ==
              [(name, zoom) for name, *_ in SCENES for zoom in (12, 48, 256)], key+' missing scene')
        check(any(s['lines'] for s in run['scenes']), key+' no line geometry')
        for name in ['tokyo', 'berlin', 'dateline']:
            scenes = [s for s in run['scenes'] if s['scene'] == name]
            for field in ['areas', 'roads', 'chinese', 'pickedCount']:
                check(any(s[field] for s in scenes), key+' '+name+' missing '+field)
        for source, scene in zip(ref['scenes'], run['scenes']):
            prefix = f"{key}/{scene['scene']}/{scene['zoom']}"
            check(scene['raster'] and scene['gridLines'], prefix+' raster/grid missing')
            check(max(abs(a-b) for a, b in zip(scene['center'], scene['inverse'])) < 1e-7,
                  prefix+' coordinate round trip')
            check(scene['ms'] <= 2000 and scene['queryMs'] <= 2000, prefix+' zoom/query budget')
            if scene['scene'] == 'dateline':
                check(scene['sides'] == [-1, 1] and scene['bounds'][0] > scene['bounds'][2],
                      prefix+' longitude wrap')
            if scene['scene'] != 'chengdu':
                check(scene['visible'] and scene['pickedCount'] and scene['queryCount'], prefix+' empty scene')
            if i % 3:
                for field in ['querySHA256', 'pickedSHA256', 'anchorsSHA256', 'shapesSHA256', 'labelsSHA256',
                              'hits', 'visible', 'bounds', 'roads', 'rails']:
                    check(scene[field] == source[field], prefix+' mismatch '+field)
                error = scene['pixelError'] = pixel_error(folder, source, scene)
                check(max(error['meanAbsoluteRGBA']) <= 1 and error['relativeAlphaError'] <= .05,
                      prefix+' pixel mismatch')
    report.update(failures=failures, **{'pass': not failures})
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = validate(run(args.site, args.output), args.output.with_suffix('.images'))
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({'pass': report['pass'], 'failures': report['failures']}))
    raise SystemExit(0 if report['pass'] else 1)
