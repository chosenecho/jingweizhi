(function(root){
 'use strict';
 function queryState(search){const p=new URLSearchParams(search);if(p.has('spatial')){const q=JSON.parse(p.get('spatial'));if(!q||!['bounds','polygon','multipolygon','radius'].includes(q.type))throw Error('空间条件无效');return q}if(p.has('bbox'))return {type:'bounds',bounds:JSON.parse(p.get('bbox'))};return null}
 function point(p){return Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&Math.abs(p[0])<=180&&Math.abs(p[1])<=90}
 function queryBounds(q){if(q.type==='radius'){
   if(!point(q.center)||!Number.isFinite(q.radiusKm)||q.radiusKm<0)throw Error('半径或中心无效');
   const [x,y]=q.center,angle=(q.radiusKm+1e-9)/6371.0088,dy=angle*180/Math.PI;
   const s=Math.max(-90,y-dy),n=Math.min(90,y+dy);
   if(s===-90||n===90)return [-180,s,180,n];
   const dx=Math.asin(Math.min(1,Math.sin(angle)/Math.cos(y*Math.PI/180)))*180/Math.PI;
   const wrap=v=>v>180?v-360:v< -180?v+360:v;
   return [wrap(x-dx),s,wrap(x+dx),n];
  }if(q.type==='bounds'){const b=q.bounds;if(!Array.isArray(b)||b.length!==4||!b.every(Number.isFinite)||Math.abs(b[0])>180||Math.abs(b[2])>180||b[1]<-90||b[3]>90||b[1]>b[3])throw Error('矩形无效');return b}const polygons=q.type==='multipolygon'?q.polygons:q.type==='polygon'?[q.rings]:null;if(!Array.isArray(polygons)||!polygons.length)throw Error('多边形无效');const pts=polygons.flat(2);if(!pts.every(point))throw Error('多边形坐标无效');const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);if(q.pole==='north')return [-180,Math.min(...ys),180,90];
  if(q.pole==='south')return [-180,-90,180,Math.max(...ys)];
  if(Math.max(...xs)-Math.min(...xs)>180)return [-180,Math.min(...ys),180,Math.max(...ys)];return [Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)]}
 function intersects(a,b){const xs=b[0]<=b[2]?[[b[0],b[2]]]:[[b[0],180],[-180,b[2]]];return a[1]<=b[3]&&a[3]>=b[1]&&xs.some(([w,e])=>a[0]<=e&&a[2]>=w)}
 function* scan(tiles,q,quantity,spatial,batchSize=4096){
  queryBounds(q);
  if(!['elevation','population_per_cell'].includes(quantity))throw Error('栅格量纲无效');
  const contains=spatial.compilePoint(q);
  let selected=0,valid=0,sum=0,weights=0,visited=0;
  let sourceValid=tiles.some(t=>t.contributions)?0:null;
  for(const t of tiles)for(let r=0;r<t.height;r++){
   const y=t.north+(r+.5)*t.dy;
   const w=Math.sin((t.north+r*t.dy)*Math.PI/180)-Math.sin((t.north+(r+1)*t.dy)*Math.PI/180);
   for(let c=0;c<t.width;c++){
    if(contains([t.west+(c+.5)*t.dx,y])){
     selected++;const v=t.values[r*t.width+c];
     if(v!==null&&Number.isFinite(v)){
      valid++;
      if(sourceValid!==null){
       const n=t.contributions?.[r*t.width+c];
       if(!Number.isSafeInteger(n)||n<=0)throw Error('原始像元计数无效');
       sourceValid+=n;
      }
      if(quantity==='population_per_cell'){if(v<0)throw Error('人口负值无效');sum+=v}
      else {sum+=v*w;weights+=w}
     }
    }
    if(++visited%batchSize===0)yield;
   }
  }
  return {...(sourceValid===null?{}:{sourceValid}),selected,valid,missing:selected-valid,value:valid?(quantity==='elevation'?sum/weights:sum):null};
 }
 function aborted(signal){if(signal?.aborted){const e=Error('已取消');e.name='AbortError';throw e}}
 function summarize(tiles,q,quantity,spatial){const it=scan(tiles,q,quantity,spatial);let step;do{step=it.next()}while(!step.done);return step.value}
 async function summarizeAsync(tiles,q,quantity,spatial,options={}){
  const {signal,batchSize=4096,yieldTask=()=>new Promise(resolve=>setTimeout(resolve,0))}=options;
  if(!Number.isInteger(batchSize)||batchSize<1)throw Error('batchSize must be a positive integer');
  const it=scan(tiles,q,quantity,spatial,batchSize);
  for(;;){aborted(signal);const step=it.next();if(step.done)return step.value;await yieldTask();}
 }
 async function loadChunks(chunks,load,options={}){
  const {signal,concurrency=4}=options;
  if(!Number.isInteger(concurrency)||concurrency<1)throw Error('concurrency must be a positive integer');
  const result=new Array(chunks.length);let next=0;
  await Promise.all(Array.from({length:Math.min(concurrency,chunks.length)},async()=>{
   for(;;){aborted(signal);const i=next++;if(i>=chunks.length)return;result[i]=await load(chunks[i],signal);aborted(signal)}
  }));
  return result;
 }
 function resolutionText(resolution){
  const seconds=Math.min(...resolution)*60<1;
  return resolution.map(n=>Number((n*(seconds?3600:60)).toFixed(3))).join(' × ')+(seconds?' 角秒':' 角分');
 }
 const api={resolutionText,queryState,queryBounds,intersects,summarize,summarizeAsync,loadChunks};if(typeof module!=='undefined')module.exports=api;root.MapRaster=api;
 if(typeof document==='undefined')return;
 function mount(){const parent=document.getElementById('mapPlatform'),index=root.MAP_RASTER_INDEX;if(!parent||!index)return;const panel=document.createElement('section');panel.id='mapRasterPanel';const title=document.createElement('h3');title.textContent='离线栅格选区统计';panel.append(title);const label=document.createElement('label');label.textContent='选择栅格 ';const select=document.createElement('select');select.setAttribute('aria-label','离线栅格');label.append(select);panel.append(label);for(const d of [{id:'',label:'关闭栅格统计'},...index.datasets.filter(d=>!d.visualOnly)]){const o=document.createElement('option');o.value=d.id;o.textContent=d.label;select.append(o)}const note=document.createElement('p');note.style.overflowWrap='anywhere';note.textContent='使用地图空间条件中的矩形、半径或多边形及洞，按像元中心取样。人口为模型估计，缺失及被掩膜像元不作零。';panel.append(note);const status=document.createElement('p');status.setAttribute('role','status');status.style.overflowWrap='anywhere';panel.append(status);const retry=document.createElement('button');retry.textContent='重新计算栅格';panel.append(retry);parent.append(panel);let version=0,last='',controller=null,cache=root.MAP_RASTER_TILES||(root.MAP_RASTER_TILES={});
 function load(chunk,signal){aborted(signal);if(cache[chunk.key])return Promise.resolve(cache[chunk.key]);return new Promise((resolve,reject)=>{
  if(!/^map-raster-[-a-z0-9]+\.js$/.test(chunk.file))return reject(Error('分片路径无效'));
  const script=document.createElement('script');let settled=false;
  const timer=setTimeout(()=>done(Error('分片超时')),30000);
  function cancel(){const e=Error('已取消');e.name='AbortError';done(e)}
  function done(err){if(settled)return;settled=true;clearTimeout(timer);signal?.removeEventListener('abort',cancel);script.onload=null;script.onerror=null;script.remove();if(err)reject(err);else cache[chunk.key]?resolve(cache[chunk.key]):reject(Error('分片缺失'))}
  signal?.addEventListener('abort',cancel,{once:true});script.src=chunk.file+(chunk.version?'?v='+encodeURIComponent(chunk.version):'');script.onload=()=>done();script.onerror=()=>done(Error('分片读取失败'));document.head.append(script);
 })}
 async function refresh(){controller?.abort();const current=new AbortController();controller=current;const token=++version,d=index.datasets.find(d=>d.id===select.value);status.textContent='';retry.textContent='重新计算栅格';if(!d)return;try{const q=queryState(location.search);if(!q){status.textContent='请先在设施空间查询中应用矩形、半径或多边形条件。'+(d.method||'')+' '+d.source+' · '+d.license;return}if(!root.MapSpatial)throw Error('空间计算模块缺失');root.MapSpatial.queryAreaKm2(q);const b=queryBounds(q);retry.textContent='取消栅格计算';status.textContent='正在读取本地栅格分片…';const tiles=await loadChunks(d.chunks.filter(c=>intersects(c.bounds,b)).map(c=>({...c,version:d.sha256})),load,{signal:current.signal});if(token!==version)return;status.textContent='正在分批计算栅格…';const result=await summarizeAsync(tiles,q,d.quantity,root.MapSpatial,{signal:current.signal});if(token!==version)return;status.textContent=`${d.label} · ${d.date} · ${d.source} · 分辨率 ${resolutionText(d.resolution)}。${result.value===null?'无有效数据':d.quantity==='elevation'?'面积加权平均高程约 '+result.value.toFixed(1)+' 米':'模型人口约 '+Math.round(result.value).toLocaleString()+' 人'}。选区内像元 ${result.selected}，有效像元 ${result.valid}，栅格内缺失 ${result.missing}（含来源掩膜，无法拆分遮挡）。栅格边界（西、南、东、北，度）约为 ${d.bounds.map(n=>Number(n.toFixed(4))).join('、')}。边界外无数据，不计入缺失数。仅统计选区内有效像元，不外推。${d.method||''}${result.sourceValid==null?'':'有效原始像元 '+result.sourceValid+' 个。'}许可 ${d.license}`}catch(error){current.abort();if(token===version)status.textContent=error.name==='AbortError'?'栅格计算已取消。':'栅格统计未完成。'+error.message}finally{if(token===version){controller=null;retry.textContent='重新计算栅格'}}}
 function sync(){
  const p=new URLSearchParams(location.search);
  const state=JSON.stringify([select.value,p.get('spatial'),p.get('bbox')]);
  if(state!==last){last=state;refresh()}
 }
 select.onchange=sync;retry.onclick=()=>{if(controller){version++;controller.abort();controller=null;status.textContent='栅格计算已取消。';retry.textContent='重新计算栅格'}else refresh()};setInterval(sync,500);
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount,{once:true});else mount();
})(globalThis);
