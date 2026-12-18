"use strict";
mount("globe");
const globe={id:currentCode,key:currentMetric,year:currentYear,paint:false,scale:shadeScale(currentMetric)};
let canvas=$("earth"),space=$("space"),lon=130,lat=28,zoomLevel=1,dem,shapeLayer,shapeContext,baseImage,overlayImage;
let renderer,scene3d,camera,planet,material,shapeTexture,background,geometry,context2d,hasGL=false;
let w=1,h=1,screenR=1,requestPending=false,playing=false,spinTime=0,initial=true,dragged=false;
let selectedFacility=null, globeFacilities=[];
const validFacilityCoordinates=c=>Array.isArray(c)&&c.length===2&&c.every(Number.isFinite)&&Math.abs(c[0])<=180&&Math.abs(c[1])<=90;
const rad=Math.PI/180,meters=6371008.8;
const start=centers[globe.id]||[130,28];
const fixed=(a,min,max)=>Math.max(min,Math.min(max,a));
const projectVector=(lo,la)=>{
 const y=la*rad,x=lo*rad,r=Math.cos(y);return [Math.cos(x)*r,Math.sin(y),-Math.sin(x)*r]
};
function reliefColors(){
 const data=shapeContext.createImageData(dem.w,dem.h),pix=data.data;
 const colors=d3.scaleLinear([0,100,400,900,1800,2900,4300,6400],["#7db597","#79a878","#9aad6e","#c6be81","#b99364","#a1775c","#ded2b3","#fffbef"]).clamp(true);
 const palette=Array.from({length:256},(_,v)=>d3.rgb(colors(v*dem.unit)));
 for(let y=0;y<dem.h;y++){
  const t=Math.abs(.5-y/dem.h)*2;
  for(let x=0;x<dem.w;x++){
   const k=(y*dem.w+x)*4;
   let r,g,b;
   if(dem.pixels[k+2]){
    const col=palette[dem.pixels[k]],factor=fixed(1+(dem.pixels[k+1]-142)/153,.52,1.47);
    r=col.r*factor;g=col.g*factor;b=col.b*factor;
    if(t>.73&&y>dem.h/2||t>.81&&y<dem.h/2&&x>dem.w*.29&&x<dem.w*.43){
     const mix=fixed((t-.72)*4,.15,.84);r+=mix*(242-r);g+=mix*(249-g);b+=mix*(233-b)
    }
   }else{r=12+16*t;g=67+28*t;b=88+19*t}
   pix[k]=r;pix[k+1]=g;pix[k+2]=b;pix[k+3]=255
  }
 }
 return data
}
function paint(){
 if(!dem)return;
 const ctx=shapeContext,path=d3.geoPath(d3.geoEquirectangular().scale(dem.w/(2*Math.PI)).translate([dem.w/2,dem.h/2]).precision(.14),ctx);
 if(!globe.paint)ctx.putImageData(baseImage,0,0);
 else{ctx.fillStyle="#123f52";ctx.fillRect(0,0,dem.w,dem.h)}
 ctx.lineJoin="round";
 for(const f of earthFeatures){
  const id=f.properties.id;
  ctx.beginPath();path(f);
  if(globe.paint){ctx.fillStyle=globe.scale.scale(mappedPoint(id,globe.key,globe.year)?.value);ctx.fill()}
  ctx.lineWidth=.9;ctx.strokeStyle=globe.paint?"#113740":"#d1edd695";ctx.stroke()
 }
 if($("gridShow").checked){
  ctx.beginPath();path(graticule);ctx.lineWidth=.75;ctx.strokeStyle="#dff6fa44";ctx.stroke()
 }
 if(chunks.has(globe.id)){
  ctx.beginPath();for(const f of chunks.get(globe.id))path(f);
  ctx.strokeStyle="#11343b";ctx.lineWidth=4;ctx.stroke();ctx.strokeStyle="#fff8bb";ctx.lineWidth=2.2;ctx.stroke()
 }
 if(shapeTexture)shapeTexture.needsUpdate=true;
 if(!hasGL)overlayImage=ctx.getImageData(0,0,dem.w,dem.h).data;
 queueRender()
}
function prepareGL(){
 if(params.get("mode")==="flat"||!window.THREE)return false;
 try{
  const gl=canvas.getContext("webgl2",{alpha:true,antialias:true,preserveDrawingBuffer:true,powerPreference:"low-power"});
  if(!gl)return false;
  renderer=new THREE.WebGLRenderer({canvas,context:gl,alpha:true,antialias:true,preserveDrawingBuffer:true});
  renderer.setClearColor(0x000000,0);renderer.outputColorSpace=THREE.SRGBColorSpace;
  scene3d=new THREE.Scene();camera=new THREE.OrthographicCamera(-1,1,1,-1,.01,14);
  shapeTexture=new THREE.CanvasTexture(shapeLayer);
  shapeTexture.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy());
  shapeTexture.colorSpace=THREE.SRGBColorSpace;
  const segments=innerWidth<650?384:640;
  geometry=new THREE.SphereGeometry(1,segments,segments/2);
  const pos=geometry.attributes.position,points=pos.array.slice(),elev=new Float32Array(pos.count);
  for(let j=0;j<pos.count;j++){
   const u=geometry.attributes.uv.getX(j),v=geometry.attributes.uv.getY(j);
   let ix=dem.offset(u*360-180,(v-.5)*180);
   elev[j]=dem.pixels[ix]*dem.unit/meters
  }
  geometry.userData={points,elev};
  material=new THREE.MeshStandardMaterial({map:shapeTexture,roughness:1,metalness:0});
  planet=new THREE.Mesh(geometry,material);scene3d.add(planet);
  scene3d.add(new THREE.AmbientLight(0xf2f8ff,1.88));
  const light=new THREE.DirectionalLight(0xfff6de,2.25);light.position.set(-2,3,-1);scene3d.add(light);scene3d.userData.light=light;
  canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();fallback()},{once:true});
  return true
 }catch(e){console.info("使用正射视图",String(e));return false}
}
function displacement(){
 const factor=Number($("exaggeration").value);$("factor").textContent=factor+"×";
 if(!hasGL)return;
 const pos=geometry.attributes.position,{points,elev}=geometry.userData;
 for(let j=0;j<pos.count;j++){
  const t=1+factor*elev[j];pos.setXYZ(j,points[3*j]*t,points[3*j+1]*t,points[3*j+2]*t)
 }
 pos.needsUpdate=true;geometry.computeVertexNormals();geometry.computeBoundingSphere();queueRender()
}
function fallback(){
 hasGL=false;
 if(renderer)renderer.setAnimationLoop(null);
 if(!canvas.getContext("2d")){
  const b=canvas.cloneNode(false);canvas.replaceWith(b);canvas=b
 }
 context2d=canvas.getContext("2d");
 $("engine").textContent="正射球面 · 无立体高程";
 $("exaggeration").disabled=true;$("factor").textContent="关";
 bind();paint();size()
}
function size(){
 const rect=space.getBoundingClientRect();
 w=Math.max(1,Math.round(rect.width));h=Math.max(1,Math.round(rect.height));
 $("facilityPoints").width=w;$("facilityPoints").height=h;
 if(hasGL){renderer.setPixelRatio(Math.min(devicePixelRatio||1,2));renderer.setSize(w,h,false)}
 else{canvas.width=w;canvas.height=h}
 queueRender()
}
function orient(){
 const c=projectVector(lon,lat),e=projectVector(lon+90,0),n=projectVector(lon,lat+90);
 return {c,e,n}
}
function eachFrame(){
 requestPending=false;
 if(!dem||initial)return;
 if(playing){
  const now=performance.now();lon+=Math.min(.08,(now-spinTime)/1000)*5;spinTime=now;queueRender()
 }
 lat=fixed(lat,-89.7,89.7);lon=((lon+540)%360)-180;
 screenR=Math.min(w,h)*.463*zoomLevel;
 const {c,e,n}=orient();
 if(hasGL){
  camera.left=-w/(2*screenR);camera.right=-camera.left;
  camera.top=h/(2*screenR);camera.bottom=-camera.top;
  camera.position.set(...c).multiplyScalar(4);camera.up.set(...n);camera.lookAt(0,0,0);camera.updateProjectionMatrix();
  scene3d.userData.light.position.set(...c.map((v,j)=>2.4*v+1.45*n[j]-1.1*e[j]));
  renderer.render(scene3d,camera)
 }else{
  const img=context2d.createImageData(w,h),pix=img.data;
  const minX=Math.max(0,Math.floor(w*.5-screenR)),maxX=Math.min(w,Math.ceil(w*.5+screenR));
  for(let py=Math.max(0,Math.floor(h*.5-screenR));py<Math.min(h,h*.5+screenR);py++){
   const b=(h/2-py)/screenR,bb=b*b;
   for(let px=minX;px<maxX;px++){
    const a=(px-w/2)/screenR,t=1-a*a-bb;if(t<0)continue;
    const z=Math.sqrt(t),vx=z*c[0]+a*e[0]+b*n[0],vy=z*c[1]+b*n[1],vz=z*c[2]+a*e[2]+b*n[2];
    const idx=dem.offset(Math.atan2(-vz,vx)/rad,Math.asin(fixed(vy,-1,1))/rad),q=4*(py*w+px),sun=.67+z*.38+b*.12-a*.08;
    pix[q]=overlayImage[idx]*sun;pix[q+1]=overlayImage[idx+1]*sun;pix[q+2]=overlayImage[idx+2]*sun;pix[q+3]=255
   }
  }
  context2d.putImageData(img,0,0)
 }
 $("centerPoint").textContent=`中心　${Math.abs(lat).toFixed(1)}°${lat>=0?"N":"S"}　${Math.abs(lon).toFixed(1)}°${lon>=0?"E":"W"}`;
 let visibleFacilities=0;const points=$("facilityPoints").getContext("2d");points.clearRect(0,0,w,h);
 for(const object of globeFacilities){if(!validFacilityCoordinates(object.coordinates))continue;const fp=projectVector(...object.coordinates),dot=a=>a[0]*fp[0]+a[1]*fp[1]+a[2]*fp[2];if(dot(c)<=.02)continue;const x=w/2+screenR*dot(e),y=h/2-screenR*dot(n);if(x<0||x>w||y<0||y>h)continue;visibleFacilities++;points.beginPath();points.arc(x,y,3,0,2*Math.PI);points.fillStyle="#ffba45";points.fill();points.strokeStyle="#173b40";points.lineWidth=1;points.stroke()}
 $("facilityPoints").dataset.visible=String(visibleFacilities);
 const marker=$("facilityMarker"),coords=selectedFacility?.coordinates;
 if(validFacilityCoordinates(coords)){
  const fp=projectVector(...coords),dot=a=>a[0]*fp[0]+a[1]*fp[1]+a[2]*fp[2],x=w/2+screenR*dot(e),y=h/2-screenR*dot(n);
  marker.hidden=dot(c)<=.02||x<0||x>w||y<0||y>h;marker.style.left=x+"px";marker.style.top=y+"px";
 }else marker.hidden=true;
 const tag=$("earthTag"),point=centers[globe.id];
 if(!point){tag.hidden=true;return}
 const p=projectVector(...point),dot=a=>a[0]*p[0]+a[1]*p[1]+a[2]*p[2];
 const x=w/2+screenR*dot(e),y=h/2-screenR*dot(n)-9;
 const margin=Math.max(38,tag.textContent.length*7.5+15);
 tag.hidden=dot(c)<.05||x<margin||x>w-margin||y<29||y>h-18;
 tag.style.left=x+"px";tag.style.top=y+"px"
}
function queueRender(){if(!requestPending){requestPending=true;requestAnimationFrame(eachFrame)}}
function setSpin(v){
 playing=v;spinTime=performance.now();$("spin").setAttribute("aria-pressed",v);
 $("spin").textContent=v?"停止旋转":"自动旋转";queueRender()
}
function centerOn(ll){
 if(!ll)return;setSpin(false);[lon,lat]=ll;zoomLevel=1;queueRender()
}
function setZoom(v){zoomLevel=fixed(v,.7,5);queueRender()}
function at(x,y){
 const a=(x-w/2)/screenR,b=(h/2-y)/screenR,zz=1-a*a-b*b;if(zz<0)return;
 const {c,n,e}=orient(),p=c.map((v,i)=>Math.sqrt(zz)*v+a*e[i]+b*n[i]);
 return locate([Math.atan2(-p[2],p[0])/rad,Math.asin(fixed(p[1],-1,1))/rad])
}
const touches=new Map();
function bind(){
 const distance=()=>{const [a,b]=[...touches.values()];return Math.hypot(a.x-b.x,a.y-b.y)};
 canvas.onpointerdown=e=>{
  if(e.button!==0)return;
  canvas.focus({preventScroll:true});canvas.setPointerCapture(e.pointerId);
  setSpin(false);touches.set(e.pointerId,{x:e.clientX,y:e.clientY,sx:e.clientX,sy:e.clientY});dragged=touches.size>1
 };
 canvas.onpointermove=e=>{
  const p=touches.get(e.pointerId);if(!p)return;
  const dx=e.clientX-p.x,dy=e.clientY-p.y;
  let before=touches.size===2?distance():0;
  p.x=e.clientX;p.y=e.clientY;
  if(before){setZoom(zoomLevel*distance()/before);return}
  if(Math.hypot(p.x-p.sx,p.y-p.sy)>3)dragged=true;
  if(!dragged)return;
  lon-=dx/(rad*screenR*Math.max(.33,Math.cos(lat*rad)));lat+=dy/(rad*screenR);
  queueRender()
 };
 canvas.onpointerup=e=>{const ok=touches.has(e.pointerId)&&!dragged;touches.delete(e.pointerId);if(ok){const i=at(e.offsetX,e.offsetY);if(i)selectCountry(i,false)}};
 canvas.onpointercancel=canvas.onlostpointercapture=e=>touches.delete(e.pointerId);
 canvas.onwheel=e=>{e.preventDefault();setZoom(zoomLevel*Math.exp(-Math.sign(e.deltaY)*.15))};
 canvas.onkeydown=e=>{
  if(!["ArrowLeft","ArrowRight","ArrowUp","ArrowDown","Home","=","+","-"," "].includes(e.key))return;
  e.preventDefault();if(e.key===" "){setSpin(!playing);return}
  setSpin(false);
  if(e.key==="ArrowRight")lon+=7/zoomLevel;if(e.key==="ArrowLeft")lon-=7/zoomLevel;
  if(e.key==="ArrowUp")lat+=7/zoomLevel;if(e.key==="ArrowDown")lat-=7/zoomLevel;
  if(e.key==="Home")centerOn(start);if(e.key==="+"||e.key==="=")setZoom(zoomLevel*1.25);if(e.key==="-")setZoom(zoomLevel/1.25);
  queueRender()
 }
}

function update(){
 const m=metrics[globe.key];
 if(!params.has("mapOrigin")&&!params.has("object")){
  const url=new URL(location.href);
  for(const [key,value] of Object.entries({id:globe.id,m:globe.key,y:globe.year}))url.searchParams.set(key,value);
  if(url.search!==location.search)try{history.replaceState(null,"",url)}catch{}
 }
 $("earthTag").textContent=ent[globe.id][0];
 $("metricInfo").textContent=`${m.label}　/　${m.unit}　↗`;
 $("physical").setAttribute("aria-pressed",!globe.paint);$("thematic").setAttribute("aria-pressed",globe.paint);
 all("#yearBar button").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.year===globe.year));
 mapDetails($("selectionBody"),globe.id,globe.key,globe.year,changeMetric,()=>centerOn(centers[globe.id]));paint()
}
function selectCountry(i,focus=true){globe.id=i;if(focus)centerOn(centers[i]);update()}
function changeMetric(k){
 globe.key=k;globe.paint=true;globe.scale=shadeScale(k);
 update()
}
$("yearBar").innerHTML=years.map(y=>`<button data-year="${y}">${y}</button>`).join("");
$("yearBar").onclick=e=>{const b=e.target.closest("button");if(b){globe.year=+b.dataset.year;globe.paint=true;update()}};
$("physical").onclick=()=>{globe.paint=false;update()};$("thematic").onclick=()=>{globe.paint=true;update()};
$("metricInfo").onclick=()=>proof(globe.key,globe.id,globe.year);
$("chooseMetric").onclick=()=>pickMetric(globe.key,changeMetric);
$("terrainInfo").onclick=()=>{
 if(globe.paint)return explanation(globe.key,globe.scale);
 overlay("高程与地形阴影",`<p>海拔颜色从绿色的低地过渡到褐色的高地。颜色同时叠加了模拟光照。高纬区域略作浅色处理，未使用实测积雪图层。</p><div class="controls">${[[0,"#7db597"],[400,"#9aad6e"],[900,"#c6be81"],[1800,"#b99364"],[2900,"#a1775c"],[4300,"#ded2b3"],[6400,"#fffbef"]].map(([level,color])=>`<span><i style="display:inline-block;background:${color};height:12px;width:24px"></i> ${level} m</span>`).join("")}</div><p>NOAA NCEI ETOPO 2022，陆地高程汇总至 7.5 角分。显示纹理以 35 米为一级，低于海平面的部分按 0 米画出。地图只显示研究范围的陆地。阴影、色带与球面起伏用于阅读大尺度地貌。</p><p class="note">立体模式沿球面法线方向放大高程。正射模式只显示带阴影的纹理。选择年份会自动切换至统计着色。<a href="guide.html#gis">地理数据与许可说明</a></p>`)
};
$("gridShow").onchange=paint;$("exaggeration").oninput=displacement;
$("spin").onclick=()=>setSpin(!playing);
$("plus").onclick=()=>setZoom(zoomLevel*1.24);$("minus").onclick=()=>setZoom(zoomLevel/1.24);
$("reset").onclick=()=>{globe.id=currentCode;centerOn(start);update()};
suggest("globeSearch",i=>selectCountry(i),{label:"搜索国家和地区"});
async function init(){
 update();centerOn(start);
 dem=await elevation();shapeLayer=document.createElement("canvas");shapeLayer.width=dem.w;shapeLayer.height=dem.h;
 shapeContext=shapeLayer.getContext("2d",{willReadFrequently:true});baseImage=reliefColors();
 hasGL=prepareGL();
 if(hasGL){
  $("engine").textContent="WebGL · 立体地形";bind();displacement();paint();size()
 }else fallback();
 initial=false;if(validFacilityCoordinates(selectedFacility?.coordinates))centerOn(selectedFacility.coordinates);$("loading").hidden=true;
 new ResizeObserver(size).observe(space);queueRender()
}
if(!rejectUnknownSelection("globe")){
document.addEventListener("visibilitychange",()=>{if(document.hidden)setSpin(false)});
init().catch(e=>{$("loading").textContent="地形加载失败。请完整解压离线包，或使用世界地图。";console.error(e)});


// Keep the same local object IDs and predicates as the two-dimensional map.
(function(){
 const index=globalThis.MAP_PLATFORM_INDEX,spatial=globalThis.MapSpatial;
 const box=document.createElement('section'),detail=document.createElement('section');
 box.id='globeFacilities';detail.id='globeObject';
 for(const part of [detail,box])part.setAttribute('aria-live','polite');
 $('selection').append(detail,box);
 if(!index||!spatial||!globalThis.MapLayers){box.textContent='缺少地图索引、图层配置或空间查询模块。';return}
 const p=new URLSearchParams(location.search),categories=index.categories||[],known=new Set(categories.map(c=>c.id));
 const styles=MapLayers.settings(p,categories);
 const active=p.has('layers')?p.get('layers').split(',').filter(k=>known.has(k)):
  categories.filter(c=>c.count&&(styles.preset?.pattern||/机场/).test(c.label)).map(c=>c.id);
 const nation=p.get('country')||'',query=(p.get('q')||'').trim().toLowerCase();
 const note=document.createElement('p');
 note.textContent=(styles.preset?'专题 · '+styles.preset.label+'。':'')+
  '与二维地图共用对象筛选，线面仅显示定位锚点，无坐标对象保留在列表。三维不支持二维底图、透明度与顺序、测距、选区编辑及在线影像。';
 box.before(note);
 const adjust=document.createElement('a');adjust.textContent='返回二维地图调整筛选';
 adjust.href=MapViewLinks.links(location.search).map;note.append(' ',adjust);
 if(!p.has('object'))MapViewLinks.appendReturn(note);
 const requested=p.get('object');
 if(requested&&MapViewLinks.canonicalId(index,requested)!==requested&&!active.includes('科研组织'))active.push('科研组织');
 let selectionVersion=0;
 function select(object,fromList){
  selectionVersion++;
  selectedFacility=object;
  const marker=$('facilityMarker');
  marker.setAttribute('aria-label','选中设施 '+object.name);marker.title=object.name;
  marker.onclick=()=>detail.scrollIntoView({behavior:'smooth',block:'nearest'});
  detail.replaceChildren();MapViewLinks.facts(detail,object);
  if(validFacilityCoordinates(object.coordinates)){
   centerOn(object.coordinates);
   const focus=document.createElement('button');focus.type='button';
   focus.textContent='聚焦设施';focus.onclick=()=>centerOn(object.coordinates);detail.append(focus);
  }else queueRender();
  if(fromList){
   const url=new URL(location.href);url.searchParams.set('object',object.id);
   if(!url.searchParams.has('layers'))url.searchParams.set('layers',active.join(','));
   history.replaceState(null,'',url);
  }
  const hrefs=fromList&&!p.has('mapOrigin')?MapViewLinks.fromMap(location.search,object):MapViewLinks.links(location.search,object);
  MapViewLinks.navigation(detail,hrefs,'globe');
  MapViewLinks.appendReturn(detail);
 }
 if(requested){
  detail.textContent='正在读取关联对象…';
  MapViewLinks.loadObject(index,requested,nation,active.join(','),MapViewLinks.scriptLoader).then(object=>{
   if(selectionVersion)return;
   if(object)select(object,false);
   else detail.textContent='未找到链接中的对象。请返回二维地图核对筛选条件。';
  }).catch(error=>{if(!selectionVersion)detail.textContent='对象加载失败，请检查离线包。'+error.message});
 }
 let matchesFilters,condition=null;
 try{matchesFilters=MapFilters.compile(p)}
 catch(error){box.textContent='链接中的筛选条件无效。'+error.message;return}
 try{
  if(p.has('spatial'))condition=JSON.parse(p.get('spatial'));
  else if(p.has('bbox'))condition={type:'bounds',bounds:JSON.parse(p.get('bbox'))};
  if(p.has('spatial')||p.has('bbox')){
   condition.relation=condition.relation||p.get('geometryRelation')||'intersects';
   spatial.compileQuery(condition);
   if(condition.type==='multipolygon'||condition.type==='polygon')spatial.queryAreaKm2(condition);
  }
 }catch(error){box.textContent='链接中的空间条件无效。'+error.message;return}
 let generation=0;
 async function refresh(){
  const token=++generation;box.textContent='正在读取设施…';
  const chunks=index.chunks.filter(c=>c.categories.some(id=>active.includes(id))&&(!nation||c.countries.includes(nation)));
  let failed=0;
  const objects=new Map();
  for(let i=0;i<chunks.length;i+=24){
   const results=await Promise.allSettled(chunks.slice(i,i+24).map(MapViewLinks.scriptLoader));
   if(token!==generation)return;
   for(const r of results){
    if(r.status==='rejected'){failed++;continue}
    for(const o of r.value)if(active.includes(o.category)&&(!nation||o.country===nation)&&matchesFilters(o)&&
     (!query||JSON.stringify(o).toLowerCase().includes(query)))objects.set(o.id,o);
   }
  }
  let items=[...objects.values()];
  try{if(condition)items=await spatial.queryAsync(items,condition)}
  catch(error){box.textContent='空间查询失败。'+error.message;return}
  if(token!==generation)return;
  const compare=new Intl.Collator('zh');items.sort((a,b)=>compare.compare(a.name,b.name));
  globeFacilities=items;queueRender();box.replaceChildren();
  const heading=document.createElement('h3');heading.textContent='设施筛选结果';box.append(heading);
  const status=document.createElement('p');status.id='globeFacilityStatus';
  const located=items.filter(o=>validFacilityCoordinates(o.coordinates)||o.geometry).length;
  status.textContent=`${items.length} 个筛选结果 · 可定位 ${located} · 无坐标 ${items.length-located}`+
   (failed?` · ${failed} 个分片加载失败，结果不完整。`:'');box.append(status);
  if(failed){const retry=document.createElement('button');retry.textContent='重试设施加载';retry.onclick=refresh;box.append(retry)}
  const list=document.createElement('div'),moreButton=document.createElement('button');
  box.append(list,moreButton);let shown=0;
  function more(){
   for(const o of items.slice(shown,shown+50)){
    const b=document.createElement('button');b.type='button';
    b.textContent=o.name+(validFacilityCoordinates(o.coordinates)?'':' · 无坐标');
    b.onclick=()=>{select(o,true);detail.scrollIntoView({block:'nearest'})};list.append(b);
   }
   shown=Math.min(items.length,shown+50);moreButton.hidden=shown>=items.length;
  }
  moreButton.textContent='显示更多设施';moreButton.onclick=more;more();
 }
 refresh();
})();
}
