"use strict";
mount("index");
const map=$("mapCanvas"),context=map.getContext("2d"),frame=$("mapFrame");
const scene={id:currentCode,key:currentMetric,year:params.has("y")&&params.get("y")!=="latest"?currentYear:"latest",scale:shadeScale(currentMetric)};
const tip=$("hoverTip"),layers={};
const onlineMap=globalThis.MapOnline?.create({requestRedraw:()=>queue()});
if(onlineMap)onlineMap.mount(document.querySelector(".map-attrib"));
let baseEnabled=new Set(["metric","labels"]);
const keys=["railroads","roads"];
let projection,width,height,dpr,paths,sea,grid,current=d3.zoomIdentity,relief,reliefKey=0;
let hovering="",queued=false,primed=false;
// Shared facilities UI talks to this explicit bridge, without accessing map internals.
const facilityState={objects:[],points:[],shapes:[],visibleShapes:[],hits:[],opacity:.85,selected:null,measurement:[],polygon:[],viewListeners:[],clickListeners:[],select:null};
let facilityProjection,shapeCache,pointCache;
function prepareFacilities(){
 if(facilityProjection!==projection){
  facilityProjection=projection;shapeCache=new WeakMap();pointCache=new WeakMap();
 }
 const groups=new Map(),points=[],shapes=[];
 for(const object of facilityState.objects){
  if(!object.coordinates)continue;
  let item=pointCache.get(object);
  if(!item){
   const point=projection(object.coordinates);
   if(!point?.every(Number.isFinite))continue;
   item={object,point};pointCache.set(object,item);
  }
  if(!groups.has(object.category))groups.set(object.category,[]);
  groups.get(object.category).push(item);
 }
 for(const category of new Set([...(facilityState.order||[]),...groups.keys()])){
  for(const item of groups.get(category)||[]){
   points.push(item);
   if(item.object.geometry&&item.object.geometry.type!=="Point")shapes.push(item);
  }
 }
 facilityState.points=points;facilityState.shapes=shapes;
}
function facilityHit(x,y){
 let best=null,distance=16;
 if(facilityState.opacity<=0)return null;
 for(const hit of facilityState.hits){
  const d=Math.hypot(hit.x-x,hit.y-y);
  if(hit.object?.id===facilityState.selected&&d<=9)return hit;
  if(d<=distance){distance=d;best=hit}
 }
 if(best)return best;
 const [a,b]=current.invert([x,y]);
 context.save();context.setTransform(1,0,0,1,0,0);context.lineWidth=10/current.k;
 for(let i=facilityState.visibleShapes.length-1;i>=0;i--){
  const hit=facilityState.visibleShapes[i];
  if(hit.area&&context.isPointInPath(hit.path,a,b,"evenodd")||context.isPointInStroke(hit.path,a,b)){best=hit;break}
 }
 context.restore();return best;
}
const facilityMapNote=document.createElement("div");facilityMapNote.className="facility-map-note";facilityMapNote.setAttribute("role","status");facilityMapNote.setAttribute("aria-live","polite");frame.after(facilityMapNote);
function focusCluster(hit){
 facilityState.cluster?.(hit.members);
 if(current.k>=32768){facilityMapNote.textContent=`此聚合含 ${hit.count} 个对象，已达最大缩放。可在下方聚合列表逐一查看。`;return}
 align(current.invert([hit.ax,hit.ay]),Math.min(32768,current.k*4))
}
function alpha(id){return (facilityState.layerOpacity?.[id]??100)/100}
function drawShapes(c){
 const visible=facilityState.visibleShapes=[];
 if(current.k<8||!facilityState.opacity)return;
 const level=Math.log2(current.k),extent=MapPlatformMap.getBounds();
 const geoPath=d3.geoPath(projection).digits(9);
 c.save();c.translate(current.x,current.y);c.scale(current.k,current.k);
 for(const {object} of facilityState.shapes){
  if(!alpha(object.category))continue;
  const spec=globalThis.MAP_PLATFORM_INDEX?.vectorLayers?.sources?.[object.properties?.source_id];
  if(spec&&(level<spec.minZoom||level>spec.maxZoom))continue;
  if(object.bounds&&MapSpatial.intersectsChunk&&!MapSpatial.intersectsChunk(object.bounds,extent))continue;
  let entry=shapeCache.get(object);
  if(!entry){
   const geom=MapLayers.polygonWinding(object.geometry,d3.geoArea);
   entry={object,area:/Polygon$/.test(geom.type),bounds:geoPath.bounds(geom),geom};shapeCache.set(object,entry);
  }
  const [[x0,y0],[x1,y1]]=entry.bounds;
  if(current.applyX(x0)>width||current.applyX(x1)<0||current.applyY(y0)>height||current.applyY(y1)<0)continue;
  if((x1-x0+y1-y0)*current.k<3)continue;
  entry.path??=new Path2D(geoPath(entry.geom)||"");
  const selected=object.id===facilityState.selected;
  c.strokeStyle=selected?"#fff":facilityState.colors?.[object.category]||"#194d5c";
  c.lineWidth=(selected?3.5:entry.area?1.4:2.3)/current.k;
  c.globalAlpha=facilityState.opacity*alpha(object.category);
  c.stroke(entry.path);
  if(entry.area){c.fillStyle=c.strokeStyle;c.globalAlpha*=selected?.42:.22;c.fill(entry.path,"evenodd")}
  visible.push(entry);
 }
 c.restore();
}
// Raw source anchors are independent of label placement, clustering and picking.
let anchorLayer;
function drawFacilities(c,localLabels,obstacles){
 c.save();drawShapes(c);
 const origin=frame.getBoundingClientRect();
 for(const control of frame.querySelectorAll(".map-buttons,.map-stamp,.map-online-credit:not([hidden])")){
  const rect=control.getBoundingClientRect();
  obstacles.push({x:rect.left-origin.left,y:rect.top-origin.top,width:rect.width,height:rect.height});
 }
 const {cell:size,label}=MapLayers.scale(current.k),cells=[],candidates=[];
 let visible=0,selected=null,category,group;
 const anchors=facilityState.showAnchors?[]:null;
 const cols=Math.ceil(width/size)+1;
 for(const {object,point} of facilityState.points){
  if(!facilityState.opacity||!alpha(object.category))continue;
  const x=current.applyX(point[0]),y=current.applyY(point[1]);
  if(anchors&&x>=-2&&x<=width+2&&y>=-2&&y<=height+2)anchors.push([x*dpr,y*dpr,alpha(object.category)]);
  if(x<0||x>width||y<0||y>height)continue;
  visible++;
  if(object.id===facilityState.selected){selected={object,count:1,x,y,members:[object],selected:true};continue}
  if(category!==object.category){category=object.category;group=new Map()}
  const key=Math.floor(x/size)+cols*Math.floor(y/size);
  let cell=group.get(key);
  if(!cell){cell={object,count:0,x:0,y:0,members:[]};group.set(key,cell);cells.push(cell)}
  cell.count++;cell.x+=x;cell.y+=y;cell.members.push(object);
 }
 if(anchors?.length){
  anchorLayer??=MapSymbols.makeLayer();
  c.save();c.setTransform(1,0,0,1,0,0);c.globalAlpha=facilityState.opacity;
  c.drawImage(anchorLayer(map.width,map.height,anchors,2*dpr),0,0);c.restore();
 }
 for(const cell of cells){cell.x/=cell.count;cell.y/=cell.count;if(cell.count>1)cell.object=null}
 cells.reverse();if(selected)cells.unshift(selected);
 const hits=facilityState.hits=MapLayers.place(cells,width,height,obstacles);
 let clusters=0,drawn=0;
 for(const {ax,ay,x,y} of hits)if(Math.hypot(x-ax,y-ay)>3){
  c.beginPath();c.moveTo(ax,ay);c.lineTo(x,y);c.lineWidth=1;c.strokeStyle="#183b49aa";c.stroke();
 }
 for(const hit of hits){
  const {x,y,object,radius,count,members}=hit;
  const top=members[0],color=facilityState.colors?.[top.category]||"#ffe08a";
  c.globalAlpha=facilityState.opacity*alpha(top.category);drawn+=count;
  c.beginPath();c.arc(x,y,radius,0,Math.PI*2);
  c.fillStyle=count>1?"#173b49":color;c.fill();c.strokeStyle=hit.selected?"white":count>1?color:"#173841";c.lineWidth=count>1||hit.selected?2:1;c.stroke();
  if(count>1){
   clusters++;c.font='600 10px "Segoe UI",sans-serif';c.textAlign="center";c.textBaseline="middle";c.fillStyle="#fff";
   c.fillText(count>=1000?(count/1000).toFixed(1)+"k":String(count),x,y,26);
  }
  obstacles.push({x:x-radius,y:y-radius,width:2*radius,height:2*radius});
  const named=object||members.find(m=>m.category==="城市");
  if(named?.name&&(hit.selected||named.category==="城市"&&current.k>=256||current.k>=1800)){
   candidates.push({id:named.id,text:named.name,x,y,priority:hit.selected?20:named.category==="城市"?10:5});
  }
 }
 if(globalThis.MapLabels&&baseEnabled.has("labels")&&alpha("labels")){
  c.globalAlpha=alpha("labels");c.font='11px "Segoe UI","Microsoft YaHei",sans-serif';c.textBaseline="middle";c.textAlign="center";
  for(const [i,l] of localLabels.entries()){
   const [x,y]=current.apply(l.point);
   if(x>=0&&x<=width&&y>=0&&y<=height)candidates.push({id:"local-"+i,text:l.text,x,y,priority:l.priority});
  }
  for(const item of candidates){item.width=Math.min(c.measureText(item.text).width+8,width-8);item.height=18}
  // Set a scale-dependent budget for background names. Stations often
  // repeat on several lines and can otherwise fill nearly every free pixel.
  const occupied=new Set(),prioritized=candidates.sort((a,b)=>b.priority-a.priority).filter(item=>{
   if(item.priority>7)return true;
   const size=current.k>=4000?56:86,key=Math.floor(item.x/size)+"/"+Math.floor(item.y/size);
   if(occupied.has(key))return false;
   occupied.add(key);return true;
  });
  const placed=MapLabels.layout(prioritized,{width,height},{padding:4,gap:3,offset:8,obstacles});
  for(const box of placed){c.fillStyle="#06252de8";c.beginPath();c.roundRect(box.x,box.y,box.width,box.height,3);c.fill();c.fillStyle="#fff";c.fillText(box.text,box.x+box.width/2,box.y+box.height/2,box.width-8)}
 }
 const note=facilityState.opacity<=0?"设施透明度为 0，地图标记及命中已隐藏，列表与统计不变。":
  `${label} · 视图内 ${visible} 个对象锚点，${clusters} 个聚合，${facilityState.visibleShapes.length} 处线面。数字为对象数，点击聚合可查看成员。引线连接原位置。`+
  (visible>drawn?`为避让控件和符号，另有 ${visible-drawn} 个对象仅列于清单。`:"");
 if(facilityMapNote.textContent!==note)facilityMapNote.textContent=note;

 c.globalAlpha=1;
 const line=facilityState.measurement.map(p=>current.apply(projection(p)));
 if(line.length){c.beginPath();line.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.strokeStyle="#fff";c.lineWidth=2;c.setLineDash([5,4]);c.stroke();c.setLineDash([]);for(const [x,y] of line){c.beginPath();c.arc(x,y,6,0,Math.PI*2);c.fillStyle="#ef6a45";c.fill();c.stroke()}}
 const polygon=facilityState.polygon.map(p=>current.apply(projection(p)));if(polygon.length){c.beginPath();polygon.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));if(polygon.length>2){c.closePath();c.fillStyle="#d4963970";c.fill()}c.strokeStyle="#ffdb7a";c.lineWidth=2;c.stroke();for(const [x,y] of polygon){c.beginPath();c.arc(x,y,4,0,Math.PI*2);c.fillStyle="#fff";c.fill()}}
 c.restore()
}
function resize(){
 const box=frame.getBoundingClientRect();
 const w=Math.round(box.width),h=Math.round(box.height);
 if(!w||!h)return;
 const oldCenter=projection?.invert?.(current.invert([width/2,height/2]));
 width=w;height=h;dpr=Math.min(2,window.devicePixelRatio||1);
 map.width=Math.round(width*dpr);map.height=Math.round(height*dpr);
 projection=({natural:d3.geoNaturalEarth1,equal:d3.geoEqualEarth,equirect:d3.geoEquirectangular,pacific:()=>d3.geoEquirectangular().rotate([180,0])}[$("projection").value])().precision(.15)
  .fitExtent([[Math.max(9,width*.022),6],[width-Math.max(9,width*.022),height-(width<600?31:6)]],globeShape);
 prepareFacilities();
 const path=d3.geoPath(projection).digits(6);
 paths=earthFeatures.map(f=>({id:f.properties.id,outline:new Path2D(path(f)||""),bounds:path.bounds(f)}));
 sea=new Path2D(path(globeShape));grid=new Path2D(path(graticule));
 zoom.extent([[0,0],[width,height]]).translateExtent([[-width*.16,-height*.2],[width*1.16,height*1.2]]);
 for(const k of keys)if(layers[k])prepare(k,layers[k].data);
 if(oldCenter&&oldCenter.every(Number.isFinite)&&current.k>1)align(projection(oldCenter),current.k);
 else if(!primed&&params.get("focus")==="1")focusEntity();else setZoom(d3.zoomIdentity);
 primed=true;relief=null;
 if($("reliefToggle").checked)terrain();
 queue()
}
function setZoom(t){d3.select(map).call(zoom.transform,t)}
function align(p,k){setZoom(d3.zoomIdentity.translate(width/2,height/2).scale(k).translate(-p[0],-p[1]))}
function focusEntity(){
 const c=centers[scene.id];if(!c)return;
 const q=pieces.get(scene.id),path=d3.geoPath(projection),b=path.bounds(q[0]),cr=projection(c);
 let span=1;
 for(const g of q){
  if(d3.geoArea(g)<d3.geoArea(q[0])*.01)continue;
  const d=projection(d3.geoCentroid(g));
  if(Math.hypot(d[0]-cr[0],d[1]-cr[1])>width*.114)continue;
  const r=path.bounds(g);
  span=Math.max(span,Math.abs(r[0][0]-cr[0]),Math.abs(r[1][0]-cr[0]),Math.abs(r[0][1]-cr[1])*width/height,Math.abs(r[1][1]-cr[1])*width/height)
 }
 const k=Math.min(30,Math.max(1.25,width*.34/span));align(cr,k)
}
function queue(){if(!queued){queued=true;requestAnimationFrame(()=>{queued=false;draw()})}}
function draw(){
 if(!paths)return;
 const c=context,k=current.k,cx=current.x,cy=current.y;
 c.setTransform(dpr,0,0,dpr,0,0);c.clearRect(0,0,width,height);c.save();c.translate(cx,cy);c.scale(k,k);
 c.fillStyle="#0c3b48";c.strokeStyle="#538088";c.lineWidth=.7/k;c.fill(sea);c.stroke(sea);
 c.strokeStyle="#96c5bc30";c.lineWidth=.65/k;c.stroke(grid);
 c.lineJoin="round";c.lineWidth=.62/k;c.strokeStyle="#0c3743";
 const selected=[];
 function visible(b){return b[1][0]*k+cx>=0&&b[1][1]*k+cy>=0&&b[0][0]*k+cx<=width&&b[0][1]*k+cy<=height}
 for(const {id,outline,bounds} of paths){
  if(!visible(bounds))continue;
  c.fillStyle="#dadfd4";c.fill(outline);if(baseEnabled.has("metric")){c.globalAlpha=alpha("metric");c.fillStyle=scene.scale.scale(mapPoint(id)?.value);c.fill(outline);c.globalAlpha=1}c.stroke(outline);
  if(id===scene.id)selected.push(outline);
  if(id===hovering){c.fillStyle="#fbffda52";c.fill(outline)}
 }
 if(relief&&$("reliefToggle").checked){c.globalAlpha=alpha("relief");c.drawImage(relief,0,0,width,height);c.globalAlpha=1}
 if(onlineMap){c.save();c.setTransform(dpr,0,0,dpr,0,0);onlineMap.draw(c,{width,height,project:ll=>current.apply(projection(ll)),invert:p=>projection.invert(current.invert(p))});c.restore()}
 const localLabels=globalThis.MapPlatformMap?MapDetail.draw(c,{bounds:MapPlatformMap.getBounds(),zoom:k,project:projection,enabled:baseEnabled,opacity:facilityState.layerOpacity,redraw:queue}):[];
 for(const [name,tick,color] of [["roads","roadToggle","#ffc45b"],["railroads","railToggle","#ec5c51"]]){
  if(!layers[name]||!$(tick).checked)continue;
  c.globalAlpha=alpha(name);c.lineCap="round";c.lineWidth=Math.min(k**.38*.54,1.75)/k;c.strokeStyle=color;
  for(const box of layers[name].paths)if(visible(box.bounds))c.stroke(box.line)
 }
 c.globalAlpha=1;
 for(const outline of selected){
  c.lineWidth=3.1/k;c.strokeStyle="#113e43";c.stroke(outline);
  c.lineWidth=1.7/k;c.strokeStyle="#fffbea";c.stroke(outline)
 }
 c.restore();
 const obstacles=[],ll=centers[scene.id];
 if(ll&&baseEnabled.has("labels")&&alpha("labels")){
  const point=current.apply(projection(ll)),x=point[0],y=point[1],label=ent[scene.id][0];
  if(x>0&&x<width&&y>0&&y<height){
   c.globalAlpha=alpha("labels");c.beginPath();c.arc(x,y,4.1,0,Math.PI*2);c.fillStyle="#ff8865";c.fill();c.strokeStyle="white";c.lineWidth=1.6;c.stroke();
   c.font='600 13px "Segoe UI","Microsoft YaHei",sans-serif';
   const w=Math.min(c.measureText(label).width+17,width-10),left=Math.min(width-w-3,Math.max(3,x-w/2)),top=y>40?y-36:y+10;
   c.fillStyle="#06252de8";c.beginPath();c.roundRect(left,top,w,24,4);c.fill();
   c.fillStyle="#fff";c.textBaseline="middle";c.textAlign="center";c.fillText(label,left+w/2,top+12,w-8);c.globalAlpha=1;obstacles.push({x:left,y:top,width:w,height:24},{x:x-5,y:y-5,width:10,height:10})
  }
 }
 drawFacilities(c,localLabels,obstacles);
 $("mapScale").textContent=`${fmt(k,1)}×　拖动或滚轮缩放`
}
const zoom=d3.zoom().scaleExtent([1,32768]).clickDistance(4).on("zoom",e=>{current=e.transform;tip.hidden=true;hovering="";queue()}).on("end.platform",()=>facilityState.viewListeners.forEach(fn=>fn()));
d3.select(map).call(zoom);
map.onkeydown=e=>{
 let key=e.key;
 if(["ArrowRight","ArrowLeft","ArrowUp","ArrowDown"].includes(key)){
  const [dx,dy]=({ArrowRight:[-1,0],ArrowLeft:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]})[key];
  d3.select(map).call(zoom.translateBy,dx*70/current.k,dy*70/current.k)
 }else if(key==="Home"||key==="0")setZoom(d3.zoomIdentity);
 else if(key==="+"||key==="=")$("zoomIn").click();
 else if(key==="-")$("zoomOut").click();
 else return;
 e.preventDefault()
};
function targetAt(x,y){
 const [a,b]=current.invert([x,y]);
 for(const f of paths){
  const [s,t]=f.bounds;
  if(s[0]<=a&&s[1]<=b&&t[0]>=a&&t[1]>=b&&context.isPointInPath(f.outline,a*dpr,b*dpr))return f.id
 }
}
map.addEventListener("pointermove",e=>{
 if(e.buttons||e.pointerType==="touch")return;
 const facility=facilityHit(e.offsetX,e.offsetY);
 if(facility){tip.hidden=false;tip.textContent=facility.object?facility.object.name+" · "+(facility.object.precision||"精度未注明"):facility.count+" 个设施对象 · 点击放大，列表保留独立资料";tip.style.left=Math.max(4,Math.min(width-220,e.offsetX+12))+"px";tip.style.top=Math.max(4,e.offsetY-30)+"px";map.style.cursor="pointer";return}
 const x=e.offsetX,y=e.offsetY,k=targetAt(x,y);
 if(k!==hovering){hovering=k;queue()}
 map.style.cursor=k?"pointer":"grab";tip.hidden=!k;
 if(!k)return;
 const p=mapPoint(k),v=p?.value;
 tip.innerHTML=`<b>${esc(ent[k][0])}　${k}</b><small>${p?.year||"—"}　·　${v==null?"无观测":fmt(v,3)+" "+esc(metrics[scene.key].unit)}</small>`;
 tip.style.left=(x+tip.offsetWidth+23>width?Math.max(3,x-tip.offsetWidth-12):x+13)+"px";tip.style.top=Math.min(height-tip.offsetHeight-4,Math.max(3,y+9))+"px"
});
map.onpointerleave=()=>{hovering="";tip.hidden=true;queue()};
map.onclick=e=>{const ll=projection.invert(current.invert([e.offsetX,e.offsetY]));if(facilityState.clickListeners.some(fn=>fn(ll)===true))return;const object=facilityHit(e.offsetX,e.offsetY);if(object){if(object.object)facilityState.select?.(object.object);else focusCluster(object);return}const i=targetAt(e.offsetX,e.offsetY);if(i)changeEntity(i,false)};
d3.select(map).on("dblclick.zoom",null);
map.addEventListener("dblclick",e=>{const object=facilityHit(e.offsetX,e.offsetY);if(object){e.preventDefault();if(object.object)globalThis.MapPlatformMap.focus(object.object);else focusCluster(object)}});
function prepare(k,data){
 const path=d3.geoPath(projection).digits(6),groups=new Map();
 for(const feature of data.features){
  const b=path.bounds(feature),label=Math.floor(b[0][0]*26/width)+"/"+Math.floor(b[0][1]*26/width);
  if(!groups.has(label))groups.set(label,{bounds:[[Infinity,Infinity],[-Infinity,-Infinity]],lines:[]});
  const box=groups.get(label);let line=path(feature);
  if(!line)continue;
  box.lines.push(line);
  for(let n=0;n<2;n++){box.bounds[0][n]=Math.min(box.bounds[0][n],b[0][n]);box.bounds[1][n]=Math.max(box.bounds[1][n],b[1][n])}
 }
 layers[k]={data,paths:[...groups.values()].map(b=>({bounds:b.bounds,line:new Path2D(b.lines.join(""))}))}
}
const tasks=new Set();
function layerMessage(){ $("layerStatus").textContent=tasks.size?`载入中 · ${[...tasks].join("、")}`:"交通线为概略静态底图" }
async function toggle(k,tick){
 const label=k==="roads"?"公路":"铁路";
 if($(tick).checked&&!layers[k]){
  tasks.add(label);layerMessage();
  try{await loadScript(k+".js");prepare(k,k==="roads"?roads:railroads)}
  catch(e){$(tick).checked=false;$(tick).dispatchEvent(new Event("change"));overlay("图层未载入",esc(e.message))}
  tasks.delete(label);layerMessage()
 }
 queue()
}
async function terrain(){
 const token=++reliefKey;
 if(!$("reliefToggle").checked||relief){tasks.delete("地形");layerMessage();queue();return}
 tasks.add("地形");layerMessage();
 try{
  const dem=await elevation();
  const buf=document.createElement("canvas"),w=buf.width=Math.min(1700,Math.round(width*1.35)),h=buf.height=Math.round(height*w/width);
  const c=buf.getContext("2d"),out=c.createImageData(w,h),a=out.data;
  for(let y=0;y<h;y++){
   if(token!==reliefKey)return;
   for(let x=0;x<w;x++){
    const ll=projection.invert([(x+.5)*width/w,(y+.5)*height/h]);
    if(!ll||!(Math.abs(ll[0])<=180&&Math.abs(ll[1])<=90))continue;
    const j=dem.offset(...ll);
    if(!dem.pixels[j+2])continue;
    const diff=dem.pixels[j+1]-142,i=(y*w+x)*4;
    a[i]=a[i+1]=a[i+2]=diff>0?255:0;a[i+3]=Math.min(146,Math.abs(diff)*1.75)
   }
   if(y%64===0)await new Promise(requestAnimationFrame)
  }
  c.putImageData(out,0,0);relief=buf
 }catch(e){$("reliefToggle").checked=false;$("reliefToggle").dispatchEvent(new Event("change"));overlay("地形未载入",esc(e.message))}
 finally{if(token===reliefKey){tasks.delete("地形");layerMessage();queue()}}
}
function changeEntity(i,move=true){scene.id=i;tip.hidden=true;if(move&&centers[i])focusEntity();render()}
function choose(k){
 scene.key=k;scene.scale=shadeScale(k);

 render()
}
let regionMode=params.get("area")==="region",mapSample,rankPoints;
function mapPoint(id){return rankPoints?rankPoints.get(id):mappedPoint(id,scene.key,scene.year)}
function mapRanks(m,catalogue){
 const {rows,current,neighbors,local,label,countries}=mapSample;
 const state={m:scene.key,y:scene.year};
 const rankings=route("rankings",{...state,focus:scene.id,...(local?{area:"region"}:{})});
 const domain="#domain-"+catalogue.domain;
 $("mainNav").querySelector('[href^="rankings.html"]').href=rankings;
 for(const a of document.querySelectorAll('#mainNav a[href^="profile.html"],#selectionBody a[href^="profile.html"]'))a.setAttribute("href",a.getAttribute("href").split("#")[0]+domain);
 const other=neighbors.find(r=>r.id!==scene.id)?.id||(scene.id==="USA"?"JPN":"USA");
 for(const a of document.querySelectorAll('#mainNav a[href^="compare.html"],#selectionBody a[href^="compare.html"]'))a.href=rankPair(scene.id,other,scene.key,scene.year);
 const reading=strengthPoint(scene.id,scene.key,scene.year);
 if(reading&&!current)$("mapProof").insertAdjacentText("afterend",isLocalEstimate(reading.flag)?" · 自建模型估算，不参与排名与着色":" · 不在排名样本内");
 const position=current?"第 "+current.rank+" 名":"未列入排名";
 $("mapRanking").innerHTML=`<h2>${esc(ent[scene.id][0])} · ${position}</h2>
 <label>排名与着色范围 <select id="mapArea" ${mapSample.area?"":"disabled"}>${rankScopeOptions(mapSample)}</select></label>
 <p class="note">${esc(label)} · 有效国家样本 ${rows.length} / ${countries.length}。${scene.year==="latest"?"各国年份可能不同。":""}按原始值降序排列，灰色包括范围外对象。缺少地区分组时仅显示世界排名。</p>
 <a id="mapFullRanking" href="${esc(rankings)}">查看完整排名与来源 →</a><ol style="list-style:none;padding:0">`+
 neighbors.map(r=>`<li ${r.id===scene.id?'aria-current="true" style="font-weight:bold;background:#e0efeb"':""}>
 ${r.rank} · <button class="link" data-place="${r.id}">${esc(ent[r.id][0])}</button> ${fmt(r.value,6)} ${esc(m.unit)} · ${r.year}
 <a href="${esc(route("profile",{...state,id:r.id})+domain)}">档案</a>
 ${r.id===scene.id?"当前国家":`<a href="${esc(rankPair(scene.id,r.id,scene.key,scene.year))}">加入对照</a>`}${reviewHtml(r.id,scene.key,r.year)}</li>`).join("")+"</ol>";
 $("mapArea").onchange=e=>{
  regionMode=e.target.value==="region";
  const url=new URL(location.href);
  if(regionMode)url.searchParams.set("area","region");else url.searchParams.delete("area");
  try{history.replaceState(history.state,"",url)}catch{}
  render();
 };
 for(const b of all("#mapRanking [data-place]"))b.onclick=()=>changeEntity(b.dataset.place);
}
function render(){
 document.dispatchEvent(new Event("map-metric-change"));
 const m=metrics[scene.key],s=scene.scale;
 const catalogue=comparisonMetric(scene.key);
 mapSample=catalogue?rankSample(scene.key,scene.year,scene.id,regionMode):null;
 rankPoints=mapSample?new Map(mapSample.rows.map(r=>[r.id,r])):null;
 $("topic").textContent=(catalogue?strength.domains[catalogue.domain]:domains[m.domain-1])+"　·　"+m.unit;
 $("metricName").textContent=m.label;$("mapYear").textContent=scene.year==="latest"?"最新可得":scene.year;
 $("legend").innerHTML=`<span>${compact(s.sample[0],1)}</span><b>${s.colors.map(c=>`<i style="background:${c}"></i>`).join("")}</b><span>${compact(s.sample.at(-1),1)}</span><i class="na" style="background:${s.scale(null)}"></i>缺测或排除`;
 const points=Object.keys(ent).map(mapPoint).filter(Boolean),count=points.length;const py=[...new Set(points.map(p=>p.year))].sort();
 $("rangeCaption").textContent=`${scene.year==="latest"?"最新可得 · "+py.join("、"):scene.year+" 年"} · ${count} 个${mapSample?"排名国家":"国家和地区"}有值`;
 $("mapSource").textContent=`数据 ${m.source} · ${m.release}`;
 all("#yearBar button").forEach(b=>{b.setAttribute("aria-pressed",b.dataset.year===String(scene.year));b.title=mapSample?rankSample(scene.key,b.dataset.year,scene.id,regionMode).rows.length+" 个排名国家有值":Object.keys(ent).filter(id=>mappedPoint(id,scene.key,b.dataset.year)).length+" 个国家和地区有值"});
 mapDetails($("selectionBody"),scene.id,scene.key,mappedPoint(scene.id,scene.key,scene.year)?.year||(scene.year==="latest"?years.at(-1):scene.year),choose,focusEntity,scene.year);
 if(urbanReady){
  $("urbanEntry").hidden=false;
  $("urbanEntry").href=urbanHref(scene.id,scene.year);
  $("urbanEntryPlace").textContent=ent[scene.id][0]+" · "+(scene.year==="latest"?2024:scene.year)+" 年 →";
 }
 if(!catalogue){
  $("mapRanking").innerHTML='<h2>原始观测</h2><p class="note">该跨国指标尚未纳入比较目录，暂无国家排名。请在档案中查看来源或切换指标。</p>';
  queue();return;
 }
 mapRanks(m,catalogue);queue()
}
$("chooseMetric").onclick=()=>strengthPicker(scene.key,choose);$("metricInfo").onclick=()=>proof(scene.key,scene.id,mappedPoint(scene.id,scene.key,scene.year)?.year||(scene.year==="latest"?null:scene.year));
$("legendInfo").onclick=()=>explanation(scene.key,scene.scale);
$("yearBar").innerHTML=["latest",...years].map(y=>`<button data-year="${y}">${y==="latest"?"最新可得":y}</button>`).join("");
$("yearBar").onclick=e=>{const b=e.target.closest("button");if(b){scene.year=b.dataset.year==="latest"?"latest":+b.dataset.year;render()}};
$("zoomIn").onclick=()=>d3.select(map).call(zoom.scaleBy,1.75);
$("zoomOut").onclick=()=>d3.select(map).call(zoom.scaleBy,1/1.75);
$("fullMap").onclick=()=>setZoom(d3.zoomIdentity);
$("projection").onchange=resize;
$("railToggle").onchange=()=>toggle("railroads","railToggle");
$("roadToggle").onchange=()=>toggle("roads","roadToggle");
$("reliefToggle").onchange=terrain;
suggest("worldSearch",i=>changeEntity(i),{label:"搜索国家、地区或代码"});
$("featured").innerHTML=focusIds.map(i=>`<a class="btn" href="${route('profile',{id:i})}">${esc(ent[i][0])}</a>`).join("")+`<a class="btn primary" href="profile.html#browse">全部 ${ids.length} 个条目 →</a>`;
$("globalCount").textContent=`${focusIds.length} 份国别专题　·　${Object.keys(obs).length} 个国家和地区有跨国数据　·　${fmt(Object.values(totals).reduce((a,v)=>a+v,0))} 条跨国观测`;
shapeBadge($("jpShape"),"JPN");
if(!rejectUnknownSelection("index")){
render();resize();
new ResizeObserver(()=>{if(frame.clientWidth!==width||frame.clientHeight!==height)resize()}).observe(frame);
globalThis.MapPlatformMap=Object.freeze({
 setObjects(objects,options={}){
  const changed=objects!==facilityState.objects||!!options.order;
  facilityState.objects=objects;Object.assign(facilityState,options);if(changed)prepareFacilities();queue()
 },
 setAnchors(enabled){facilityState.showAnchors=enabled;if(!enabled)anchorLayer=null;queue()},
 setBase(enabled,opacity,metric){
  baseEnabled=new Set(enabled);facilityState.layerOpacity=opacity;
  if(metric&&strength.metrics[metric]&&metric!==scene.key)choose(metric);
  queue();
 },
 getMetric(){return {id:scene.id,m:scene.key,y:scene.year==="latest"?"":String(scene.year)}},
 focus(object){if(object.coordinates?.every(Number.isFinite)){
  facilityState.selected=object.id;
  if(object.geometry&&object.geometry.type!=="Point"){
   const [[x,y],[u,v]]=d3.geoPath(projection).bounds(MapLayers.polygonWinding(object.geometry,d3.geoArea));
   align([(x+u)/2,(y+v)/2],Math.min(32768,Math.max(1,.8*Math.min(width/(u-x),height/(v-y)))));
  }else align(projection(object.coordinates),Math.max(8192,current.k));
  queue();
 }},
 onView(fn){facilityState.viewListeners.push(fn)},onMapClick(fn){facilityState.clickListeners.push(fn)},
 setMeasurement(points){facilityState.measurement=points;queue()},
 setPolygon(points){facilityState.polygon=points;queue()},
 getView(){return {center:projection.invert(current.invert([width/2,height/2])),zoom:current.k,projection:$("projection").value}},
 setView(view){if(["natural","equal","equirect","pacific"].includes(view.projection)&&$("projection").value!==view.projection){$("projection").value=view.projection;resize()}if(Array.isArray(view.center)&&view.center.length===2&&view.center.every(Number.isFinite)&&Math.abs(view.center[0])<=180&&Math.abs(view.center[1])<=90&&Number.isFinite(view.zoom))align(projection(view.center),Math.min(32768,Math.max(1,view.zoom)))},
 getBounds(){
  if(current.k<1.5)return [-180,-90,180,90];
  const center=projection.invert(current.invert([width/2,height/2]));if(!center||!center.every(Number.isFinite))return [-180,-90,180,90];
  const samples=[];for(let x=0;x<=4;x++)for(let y=0;y<=4;y++){const p=projection.invert(current.invert([width*x/4,height*y/4]));if(p&&p.every(Number.isFinite)&&Math.abs(p[1])<=90)samples.push(p)}
  if(!samples.length)return [-180,-90,180,90];
  const longitudes=samples.map(p=>center[0]+((p[0]-center[0]+540)%360-180));const west=Math.min(...longitudes),east=Math.max(...longitudes),wrap=n=>((n+540)%360)-180;
  return east-west>=359?[-180,Math.min(...samples.map(p=>p[1])),180,Math.max(...samples.map(p=>p[1]))]:[wrap(west),Math.min(...samples.map(p=>p[1])),wrap(east),Math.max(...samples.map(p=>p[1]))]
 }
});
}
