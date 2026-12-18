"""Repeatable CPU projection/filter/query and Canvas/WebGL point prototype benchmark."""
import os
import argparse
import json
import platform
import hashlib
from pathlib import Path

from playwright.sync_api import sync_playwright

BENCHMARK = r'''async ({payload, mobile}) => {
 const objects=JSON.parse(payload);
 const result={userAgent:navigator.userAgent,hardwareConcurrency:navigator.hardwareConcurrency,deviceMemory:navigator.deviceMemory||null,viewport:[innerWidth,innerHeight],mobileSimulation:mobile,scenarios:[]};
 const canvas=document.createElement('canvas');canvas.width=innerWidth;canvas.height=innerHeight;document.body.append(canvas);
 const glcanvas=document.createElement('canvas');glcanvas.width=innerWidth;glcanvas.height=innerHeight;document.body.append(glcanvas);
 const ctx=canvas.getContext('2d'),gl=glcanvas.getContext('webgl',{preserveDrawingBuffer:false});let program,buffer;
 if(gl){const shader=(type,source)=>{const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s};program=gl.createProgram();gl.attachShader(program,shader(gl.VERTEX_SHADER,'attribute vec2 position;void main(){gl_Position=vec4(position,0.,1.);gl_PointSize=4.;}'));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,'precision mediump float;void main(){if(distance(gl_PointCoord,vec2(.5))>.5)discard;gl_FragColor=vec4(.14,.54,.85,1.);}'));gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);buffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buffer);const position=gl.getAttribLocation(program,'position');gl.enableVertexAttribArray(position);gl.vertexAttribPointer(position,2,gl.FLOAT,false,0,0);const ext=gl.getExtension('WEBGL_debug_renderer_info');result.webglRenderer=ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER)}else result.webglRenderer=null;
 const samples=(fn,count=10)=>{const times=[];for(let i=0;i<count;i++){const t=performance.now();fn();times.push(performance.now()-t)}const sorted=times.slice(1).sort((a,b)=>a-b);return {firstMs:times[0],repeatMedianMs:sorted[Math.floor(sorted.length/2)],maxMs:Math.max(...times),samplesMs:times}};
 for(const [name,center] of [['tokyo',[139.76,35.68]],['chengdu',[104.07,30.67]],['dateline',[179.7,-16.5]]]){
  let points;const project=samples(()=>{points=objects.map(o=>{let dx=o.coordinates[0]-center[0];dx=((dx+180)%360+360)%360-180;return [innerWidth/2+dx*40,innerHeight/2-(o.coordinates[1]-center[1])*40]})});
  const packed=new Float32Array(points.length*2);
  const pack=samples(()=>{for(let i=0;i<points.length;i++){packed[2*i]=points[i][0]/innerWidth*2-1;packed[2*i+1]=1-points[i][1]/innerHeight*2}});
  const filter=samples(()=>objects.filter(o=>o.country==='JPN'));const query=samples(()=>objects.filter(o=>{let dx=Math.abs(o.coordinates[0]-center[0]);dx=Math.min(dx,360-dx);return dx<=1&&Math.abs(o.coordinates[1]-center[1])<=1}));
  const canvasTiming=samples(()=>{ctx.clearRect(0,0,canvas.width,canvas.height);ctx.fillStyle='#2389da';for(const p of points){if(p[0]<-2||p[1]<-2||p[0]>canvas.width+2||p[1]>canvas.height+2)continue;ctx.beginPath();ctx.arc(p[0],p[1],2,0,Math.PI*2);ctx.fill()}ctx.getImageData(0,0,1,1)});
  let upload=null,webglTiming=null,webglPaintedPixels=null;if(gl){const pixel=new Uint8Array(4);upload=samples(()=>{gl.bufferData(gl.ARRAY_BUFFER,packed,gl.STATIC_DRAW);gl.finish()});webglTiming=samples(()=>{gl.clear(gl.COLOR_BUFFER_BIT);gl.drawArrays(gl.POINTS,0,points.length);gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel)});const pixels=new Uint8Array(glcanvas.width*glcanvas.height*4);gl.readPixels(0,0,glcanvas.width,glcanvas.height,gl.RGBA,gl.UNSIGNED_BYTE,pixels);webglPaintedPixels=0;for(let i=3;i<pixels.length;i+=4)if(pixels[i])webglPaintedPixels++;if(!webglPaintedPixels && points.some(p=>p[0]>=0&&p[0]<innerWidth&&p[1]>=0&&p[1]<innerHeight))throw Error('WebGL produced no visible pixels')}
  if(gl && (gl.isContextLost() || gl.getError()!==gl.NO_ERROR))throw Error('WebGL unavailable during draw');
  result.scenarios.push({name,center,objects:objects.length,visible:points.filter(p=>p[0]>=0&&p[0]<=innerWidth&&p[1]>=0&&p[1]<=innerHeight).length,project,filter,query,canvas:canvasTiming,pack,webglUpload:upload,webgl:webglTiming,webglPaintedPixels});
 }
 result.memory=performance.memory?{usedJSHeapSize:performance.memory.usedJSHeapSize,totalJSHeapSize:performance.memory.totalJSHeapSize,jsHeapSizeLimit:performance.memory.jsHeapSizeLimit}:null;return result;
}'''


def optimized_benchmark():
    # Keep BENCHMARK executable verbatim for historical comparisons. Only the
    # projection storage and 2D implementation differ, never the sample order.
    source = BENCHMARK.replace("canvas.getContext('2d')", "MapSymbols.context(canvas)")
    start = source.index("let points;const project")
    end = source.index("const packed", start)
    source = source[:start] + r"""
  const points=new Array(objects.length);
  const project=samples(()=>{
   const cx=innerWidth/2,cy=innerHeight/2;
   for(let i=0;i<objects.length;i++){
    const ll=objects[i].coordinates,p=points[i]??=[0,0];
    const dx=((ll[0]-center[0]+180)%360+360)%360-180;
    p[0]=cx+dx*40;p[1]=cy-(ll[1]-center[1])*40;
   }
  });
  """ + source[end:]
    start = source.index("ctx.clearRect")
    end = source.index("ctx.getImageData", start)
    source = source[:start] + "MapSymbols.paint(ctx,points,2,35,137,218);" + source[end:]
    # Verify the full raster outside the timed region, after both renderers.
    return source.replace("result.scenarios.push({name", r"""
  const rgba=ctx.getImageData(0,0,canvas.width,canvas.height).data;
  let canvasPaintedPixels=0;
  for(let i=3;i<rgba.length;i+=4)if(rgba[i])canvasPaintedPixels++;
  if(!canvasPaintedPixels)throw Error('Canvas produced no visible pixels');
  result.scenarios.push({canvasPaintedPixels,name""")


def run(site, optimized=False):
    site = Path(site).resolve()
    index = json.loads((site / 'map-platform-index.js').read_text('utf8').split('=', 1)[1].rstrip(';\n'))
    records = []
    for chunk in index['chunks']:
        text = (site / chunk['file']).read_text('utf8')
        records.extend({key: r[key] for key in ('coordinates', 'country', 'category')}
                       for r in json.loads(text.split(']=', 1)[1].rstrip(';\n'))
                       if r.get('coordinates') is not None)
    if not any(r['country'] == 'JPN' for r in records):
        raise ValueError('Japan filter has no matches')
    payload = json.dumps(records, ensure_ascii=False, separators=(',', ':'))
    output = {'site': str(site), 'machine': platform.platform(), 'processor': platform.processor(),
              'inputSHA256': hashlib.sha256(payload.encode()).hexdigest(),
              'objects': len(records), 'inputKinds': sorted(set(r['category'] for r in records)), 'runs': []}
    output['variant'] = 'cpu-anchor-layer' if optimized else 'original'
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None)
        output['browser'] = browser.version
        for mobile in [False, True]:
            context = browser.new_context(viewport={'width': 390 if mobile else 1440, 'height': 844 if mobile else 900},
                                          is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
            page = context.new_page()
            page.set_content('<meta name="viewport" content="width=device-width, initial-scale=1"><body></body>')
            if optimized:
                page.add_script_tag(path=str(site / 'map-symbols.js'))
            output['runs'].append(page.evaluate(optimized_benchmark() if optimized else BENCHMARK, {'payload': payload, 'mobile': mobile}))
            context.close()
        browser.close()
    if __package__:
        from .map_render_budget import assess
    else:
        from map_render_budget import assess
    output.update(assess(output))
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site')
    parser.add_argument('--output')
    parser.add_argument('--optimized', action='store_true', help='Time the shipped CPU anchor layer')
    args = parser.parse_args()
    result = run(args.site, args.optimized)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(text, encoding='utf8')
    else:
        print(text)
    raise SystemExit(0 if result['pass'] else 1)
