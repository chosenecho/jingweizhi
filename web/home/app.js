"use strict";
mount("index");
const map=$("mapCanvas"),context=map.getContext("2d"),frame=$("mapFrame");
const scene={id:currentCode,key:strength.metrics[currentMetric]?currentMetric:"SP.POP.TOTL",year:params.has("y")?currentYear:"latest",scale:shadeScale(currentMetric)};
const tip=$("hoverTip"),layers={};
const keys=["railroads","roads"];
let projection,width,height,dpr,paths,sea,grid,current=d3.zoomIdentity,relief,reliefKey=0;
let hovering="",queued=false,primed=false;
function resize(){
 const box=frame.getBoundingClientRect();
 const w=Math.round(box.width),h=Math.round(box.height);
 if(!w||!h)return;
 const oldCenter=projection?.invert?.(current.invert([width/2,height/2]));
 width=w;height=h;dpr=Math.min(2,window.devicePixelRatio||1);
 map.width=Math.round(width*dpr);map.height=Math.round(height*dpr);
 projection=({natural:d3.geoNaturalEarth1,equal:d3.geoEqualEarth,equirect:d3.geoEquirectangular}[$("projection").value])().precision(.15)
  .fitExtent([[Math.max(9,width*.022),6],[width-Math.max(9,width*.022),height-(width<600?31:6)]],globeShape);
 const path=d3.geoPath(projection);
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
  c.fillStyle=scene.scale.scale(mapPoint(id)?.value);c.fill(outline);c.stroke(outline);
  if(id===scene.id)selected.push(outline);
  if(id===hovering){c.fillStyle="#fbffda52";c.fill(outline)}
 }
 if(relief&&$("reliefToggle").checked)c.drawImage(relief,0,0,width,height);
 for(const [name,tick,color] of [["roads","roadToggle","#ffc45b"],["railroads","railToggle","#ec5c51"]]){
  if(!layers[name]||!$(tick).checked)continue;
  c.lineCap="round";c.lineWidth=Math.min(k**.38*.54,1.75)/k;c.strokeStyle=color;
  for(const box of layers[name].paths)if(visible(box.bounds))c.stroke(box.line)
 }
 for(const outline of selected){
  c.lineWidth=3.1/k;c.strokeStyle="#113e43";c.stroke(outline);
  c.lineWidth=1.7/k;c.strokeStyle="#fffbea";c.stroke(outline)
 }
 c.restore();
 const ll=centers[scene.id];
 if(ll){
  const point=current.apply(projection(ll)),x=point[0],y=point[1],label=ent[scene.id][0];
  if(x>0&&x<width&&y>0&&y<height){
   c.beginPath();c.arc(x,y,4.1,0,Math.PI*2);c.fillStyle="#ff8865";c.fill();c.strokeStyle="white";c.lineWidth=1.6;c.stroke();
   c.font='600 13px "Segoe UI","Microsoft YaHei",sans-serif';
   const w=Math.min(c.measureText(label).width+17,width-10),left=Math.min(width-w-3,Math.max(3,x-w/2)),top=y>40?y-36:y+10;
   c.fillStyle="#06252de8";c.beginPath();c.roundRect(left,top,w,24,4);c.fill();
   c.fillStyle="#fff";c.textBaseline="middle";c.textAlign="center";c.fillText(label,left+w/2,top+12,w-8)
  }
 }
 $("mapScale").textContent=`${fmt(k,1)}×　拖动或滚轮缩放`
}
const zoom=d3.zoom().scaleExtent([1,36]).clickDistance(4).on("zoom",e=>{current=e.transform;tip.hidden=true;hovering="";queue()});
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
 const x=e.offsetX,y=e.offsetY,k=targetAt(x,y);
 if(k!==hovering){hovering=k;queue()}
 map.style.cursor=k?"pointer":"grab";tip.hidden=!k;
 if(!k)return;
 const p=mapPoint(k),v=p?.value;
 tip.innerHTML=`<b>${esc(ent[k][0])}　${k}</b><small>${p?.year||"—"}　·　${v==null?"无观测":fmt(v,3)+" "+esc(metrics[scene.key].unit)}</small>`;
 tip.style.left=(x+tip.offsetWidth+23>width?Math.max(3,x-tip.offsetWidth-12):x+13)+"px";tip.style.top=Math.min(height-tip.offsetHeight-4,Math.max(3,y+9))+"px"
});
map.onpointerleave=()=>{hovering="";tip.hidden=true;queue()};
map.onclick=e=>{const i=targetAt(e.offsetX,e.offsetY);if(i)changeEntity(i,false)};
function prepare(k,data){
 const path=d3.geoPath(projection).digits(3),groups=new Map();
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
  catch(e){$(tick).checked=false;overlay("图层未载入",esc(e.message))}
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
 }catch(e){$("reliefToggle").checked=false;overlay("地形未载入",esc(e.message))}
 finally{if(token===reliefKey){tasks.delete("地形");layerMessage();queue()}}
}
function changeEntity(i,move=true){scene.id=i;tip.hidden=true;if(move&&centers[i])focusEntity();render()}
function choose(k){
 scene.key=k;scene.scale=shadeScale(k);

 render()
}
function mapPoint(id){return strength.metrics[scene.key]?strengthPoint(id,scene.key,scene.year):null}
function render(){
 const m=metrics[scene.key],s=scene.scale;
 $("topic").textContent=domains[m.domain-1]+"　·　"+m.unit;
 $("metricName").textContent=m.label;$("mapYear").textContent=scene.year==="latest"?"最新可得":scene.year;
 $("legend").innerHTML=`<span>${compact(s.sample[0],1)}</span><b>${s.colors.map(c=>`<i style="background:${c}"></i>`).join("")}</b><span>${compact(s.sample.at(-1),1)}</span><i class="na" style="background:${s.scale(null)}"></i>缺测`;
 const points=Object.keys(ent).map(mapPoint).filter(Boolean),count=points.length;const py=[...new Set(points.map(p=>p.year))].sort();
 $("rangeCaption").textContent=`${scene.year==="latest"?"最新可得 · "+py.join("、"):scene.year+" 年"} · ${count} 个国家和地区有值`;
 $("mapSource").textContent=`数据 ${m.source} · ${m.release}`;
 all("#yearBar button").forEach(b=>{b.setAttribute("aria-pressed",b.dataset.year===String(scene.year));b.title=(m.counts[b.dataset.year]||0)+" 个国家和地区有值"});
 mapDetails($("selectionBody"),scene.id,scene.key,mapPoint(scene.id)?.year||(scene.year==="latest"?years.at(-1):scene.year),choose,focusEntity);
 const ranked=strength.metrics[scene.key]?.rankings[scene.year]||[];$("mapRanking").innerHTML=`<h2>有数据的已收录国家排名</h2><p class="note">${esc(strength.scope)} ${scene.year==="latest"?"各国年份可能不同。":""} 共 ${ranked.length} 个国家参与，按数值从大到小排列。</p><a href="rankings.html?m=${scene.key}&y=${scene.year}">查看完整排名与来源 →</a><ol>`+ranked.slice(0,10).map(r=>`<li>${r.rank} · <a href="profile.html?id=${r.id}">${esc(ent[r.id][0])}</a> ${fmt(r.value,4)} ${esc(m.unit)} · ${r.year}</li>`).join("")+"</ol>";queue()
}
$("chooseMetric").onclick=()=>strengthPicker(scene.key,choose);$("metricInfo").onclick=()=>proof(scene.key,scene.id,mapPoint(scene.id)?.year||null);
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
render();resize();
new ResizeObserver(()=>{if(frame.clientWidth!==width||frame.clientHeight!==height)resize()}).observe(frame);

