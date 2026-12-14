"use strict";
mount("regions");
const regionCanvas=$("jpCanvas"),ctx=regionCanvas.getContext("2d",{alpha:false}),stage=$("jpStage");
const correction=.805,point=arg=>[arg[0]*correction,-arg[1]],unpoint=arg=>[arg[0]/correction,-arg[1]];
const localTitles={pop2025:["普查人口","人","2025"],change_pct:["五年人口增减率","%","2020–2025"],density:["人口密度","人/km²","2025"],elderly_pct:["65 岁及以上人口占比","%","2025"],median_age:["年龄中位数","岁","2025"],households:["家庭户及其他住户","户","2025"],did_share:["人口集中地区占比","%","2025"],area_km2:["统计面积","km²","2025"]};
const rasters={topojp:["海拔与晕渲","NOAA · ETOPO 2022","米",["#c5e0bd","#8fc49c","#589b7c","#898f63","#bea471","#a9816b","#efe6d0"],"0","≥ 2,300 m","60 角秒地表高程。阴影强调起伏，海岸处含跨水陆格点。"],slopejp:["地形坡度","NOAA · ETOPO 2022","度",["#e9e6cf","#d4daa9","#b0c286","#d1a55e","#ae5e3c","#652d35"],"0°","≥ 27°","依据 60 角秒地表高程和纬度修正距离估算坡度。分辨率约为一公里。"],popjp:["人口网格估计","WorldPop · 2025","人/格",["#eeefd9","#d2d2ad","#a2c7a1","#5fa696","#277479","#174b6a","#392b66","#561d43"],"0","25,000 人","WorldPop R2025A 受约束模型，联合国校准。30 角秒网格合计约 1.2343 亿人，和正式普查相差约 46.2 万人。两种资料不互相替代。"],landjp:["土地利用","国土交通省 · 2021","主类",["#e3c36a","#2d7d5c","#ca6449","#4c9fd2","#bbb28f"],"","","每格约一公里。排除海面及范围外面积后，合并田地、建成区等细项，按五组中面积最大的一组着色。各类别真实面积另见统计表。"]};
const spatialSource={topojp:"etopo.tif",slopejp:"etopo.tif",landjp:"landlist",popjp:"wpjpn.tif"};
const mainColors=["#f4f2d5","#d8e6bf","#b2d5ad","#7bbfa4","#449f92","#187a77","#09535e"],diverging=["#b14924","#db8453","#ecc097","#f3edce","#b3d8ba","#58af94","#07655c"];
const anchor=PLACES.anchors,cities=MUNICIPAL.features.map(f=>f.properties).sort((a,b)=>a.code.localeCompare(b.code)),cityBy=new Map(cities.map(c=>[c.code,c])),prefectures=JP.geo.features.map(f=>f.properties).sort((a,b)=>a.code.localeCompare(b.code)),prefBy=new Map(prefectures.map(c=>[c.code,c]));
const cityAliases=new Map(cities.map(a=>[a.code,norm([a.code,a.name,a.pref_name,REGION.city.english[a.code],prefBy.get(a.pref).en,...(PLACES.names[a.code]||[]).flat()].join(" "))]));
const boundsMap=new Map();
function prepareShape(geom){
 let path=new Path2D(),xmin=Infinity,ymin=Infinity,xmax=-Infinity,ymax=-Infinity;
 function line(coords,closed=false){
  for(let i=0;i<coords.length;i++){
   const x=coords[i][0]*correction,y=-coords[i][1];if(!i)path.moveTo(x,y);else path.lineTo(x,y);
   xmin=Math.min(xmin,x);xmax=Math.max(xmax,x);ymin=Math.min(ymin,y);ymax=Math.max(ymax,y)
  }
  if(closed)path.closePath()
 }
 if(geom.type==="Polygon")geom.coordinates.forEach(r=>line(r,true));
 if(geom.type==="MultiPolygon")geom.coordinates.forEach(p=>p.forEach(r=>line(r,true)));
 if(geom.type==="LineString")line(geom.coordinates);
 if(geom.type==="MultiLineString")geom.coordinates.forEach(r=>line(r));
 return {path,xmin,ymin,xmax,ymax}
}
const shapes=MUNICIPAL.features.map(f=>{let g=prepareShape(f.geometry);boundsMap.set(f.properties.code,g);return {...g,p:f.properties}});
const layers={},rasterImages={},trains={},memo=new Map();
let W=0,H=0,pixel=1,homeK=1,trans=d3.zoomIdentity,ready=false,frame,level="city",metric=null,base="",colors=mainColors,thresholds=[],statValues=new Map(),domainValues=[],listRows=[],curPage=0,activeStation=null,searchHits=[],overlayId=0;
const railColor="#963f72",roadColor="#cc6526",decoration="#446574";
const zoom=d3.zoom().filter(e=>(!e.ctrlKey||e.type==="wheel")&&!e.button).clickDistance(5).on("zoom",e=>{trans=e.transform;hideTip();schedule()});
d3.select(regionCanvas).call(zoom).on("dblclick.zoom",null);
function fly(x,y,k){
 const target=d3.zoomIdentity.translate(W/2,H/2).scale(Math.max(homeK*.48,Math.min(k,homeK*165))).translate(-x,-y);
 d3.select(regionCanvas).call(zoom.transform,target)
}
function resize(){
 const w=stage.clientWidth,h=stage.clientHeight;if(!w||!h||w===W&&h===H)return;
 const old=trans.invert([W/2,H/2]),z=trans.k/homeK;
 W=w;H=h;pixel=Math.min(devicePixelRatio||1,2);
 regionCanvas.width=Math.round(W*pixel);regionCanvas.height=Math.round(H*pixel);
 homeK=Math.min(W/(correction*18.7),H/17.8);zoom.scaleExtent([homeK*.48,homeK*165]);
 if(ready)fly(...old,z*homeK);else fly(137.9*correction,-37.7,homeK);
 ready=true
}
function selected(){return $("cityPick").value||$("prefPick").value}
function fitSelection(code=selected()){
 const a=anchor[code];if(!a)return;
 const k=Math.min((W-92)/Math.max((a[4]-a[2])*correction,.025),(H-130)/Math.max(a[5]-a[3],.024));
 fly((a[2]+a[4])/2*correction,-(a[3]+a[5])/2,k)
}
function schedule(){if(frame)return;frame=requestAnimationFrame(()=>{frame=null;draw()})}
function screen(lon,lat){return trans.apply(point([lon,lat]))}
function inScreen(x,y,m=5){return x>-m&&x<W+m&&y>-m&&y<H+m}
function visible(g,b){return g.xmin<b[2]&&g.ymin<b[3]&&g.xmax>b[0]&&g.ymax>b[1]}
function showToast(text){$("mapWait").textContent=text;$("mapWait").hidden=!text}
function swatch(c,label){return `<span><i class="key-dot" style="background:${c}"></i>${esc(label)}</span>`}
function stroke(path,color,w){ctx.lineWidth=w/trans.k;ctx.strokeStyle=color;ctx.stroke(path)}
function draw(){
 if(!W)return;
 const t=trans,z=t.k/homeK,b=[...t.invert([0,0]),...t.invert([W,H])];
 ctx.setTransform(pixel,0,0,pixel,0,0);
 ctx.fillStyle="#dcebef";ctx.fillRect(0,0,W,H);
 ctx.strokeStyle="#c5dbdf";ctx.lineWidth=.65;ctx.beginPath();
 const step=z>30?.1:z>6?.5:z>2?1:2;
 for(let x=Math.ceil(b[0]/correction/step)*step;x*correction<b[2];x+=step){let a=t.applyX(x*correction);ctx.moveTo(a,0);ctx.lineTo(a,H)}
 for(let y=Math.ceil(b[1]/step)*step;y<b[3];y+=step){let j=t.applyY(y);ctx.moveTo(0,j);ctx.lineTo(W,j)}
 ctx.stroke();ctx.save();ctx.translate(t.x,t.y);ctx.scale(t.k,t.k);ctx.lineJoin="round";ctx.lineCap="round";
 $("islands").hidden=z>1.25;
 const visibleShapes=shapes.filter(g=>visible(g,b));
 for(let g of visibleShapes){
  ctx.fillStyle=rasters[base]?"#f1f0dc":g.fill;
  ctx.fill(g.path,"evenodd");stroke(g.path,ctx.fillStyle,.7)
 }
 if(rasters[base]&&rasterImages[base]){
  const {image,bounds:[l,s,r,n]}=rasterImages[base];
  ctx.imageSmoothingEnabled=base!=="landjp"&&base!=="popjp";
  ctx.drawImage(image,l*correction,-n,(r-l)*correction,n-s)
 }
 const code=selected(),emph=visibleShapes.filter(g=>g.p.code===code||g.p.pref===code);
 for(let g of visibleShapes){
  if(z<1.25&&base==="stat"&&level==="pref")continue;
  stroke(g.path,rasters[base]?"#26444635":"#f9fff9a6",z>4?.72:.35)
 }
 if($("showWater").checked)for(let l of ["rivers","lakes"])for(let g of layers[l]||[])if(visible(g,b)){if(l==="lakes"){ctx.fillStyle="#89c6e8";ctx.fill(g.path)}stroke(g.path,"#237bb9",1.7)}
 if($("showHighway").checked)for(let g of layers.highways||[])if(visible(g,b)){stroke(g.path,"#fff1dc",3.05);stroke(g.path,roadColor,1.55)}
 const train=trains[$("railYear").value];
 if($("showRail").checked&&train){
  for(let g of train.paths)if(visible(g,b))stroke(g.path,railColor,z<3?.78:z<10?1.3:1.85)
 }
 for(let g of emph){stroke(g.path,"#fff9dc",3);stroke(g.path,"#b44625",1.65)}
 ctx.restore();
 pointsAndLabels(z,train);
 const center=unpoint(t.invert([W/2,H/2]));
 const metresPerPixel=111195*Math.max(.1,Math.cos(center[1]*Math.PI/180))/correction/t.k;
 const range=metresPerPixel*(W<550?58:79),p=Math.pow(10,Math.floor(Math.log10(range)));
 const dist=[5,2,1].find(a=>p*a<=range)*p;
 $("kmScale").textContent=dist>=1000?fmt(dist/1000)+" km":dist+" m";$("scaleBar").style.width=(dist/metresPerPixel)+"px"
}


let pointIndex=[];
function pointsAndLabels(z,train){
 pointIndex=[];const taken=[],high=$("showStop").checked&&train;
 function dot(x,y,r,fill,line,w=1){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();ctx.lineWidth=w;ctx.strokeStyle=line;ctx.stroke()}
 function label(title,x,y,active=false,size=13){
  ctx.font=(active?"bold ":"500 ")+size+"px 'Microsoft YaHei',sans-serif";ctx.textAlign="center";ctx.textBaseline="middle";
  let w=ctx.measureText(title).width+10;
  if(!inScreen(x,y,-7)||(!active&&(x<30||x>W-30||y<43||y>H-35))||(!active&&taken.some(r=>Math.abs(r[0]-x)<(w+r[2])/2&&Math.abs(y-r[1])<(W<500?26:21))))return;
  taken.push([x,y,w]);ctx.lineJoin="round";ctx.lineWidth=3;ctx.strokeStyle="#fffff5ed";ctx.fillStyle=active?"#743f26":"#173e44";ctx.strokeText(title,x,y);ctx.fillText(title,x,y)
 }
 if($("showQuakes").checked&&layers.quakes){
  const y=$("quakeYear").value;
  for(const f of layers.quakes){
   const p=f.properties;if(y!=="all"&&String(p.year)!==y)continue;
   const [x,v]=screen(...f.geometry.coordinates);if(!inScreen(x,v))continue;
   dot(x,v,2.6+(p.magnitude-5)*2.5,"#e9763a44","#9e351c");pointIndex.push({x,y:v,title:p.utc.slice(0,10)+" · M"+p.magnitude,sub:"USGS "+p.scale+" · 深度 "+fmt(p.depth_km)+" km"})
  }
 }
 if(high)for(const s of train.stations){
  const [x,y]=screen(s[3],s[4]);if(!inScreen(x,y))continue;
  dot(x,y,z>10?3.9:z>3?2.4:1.35,z>4?"white":railColor,railColor,z>4?1.35:.6);
  pointIndex.push({x,y,title:s[0],sub:s[1]+" · "+s[2],station:s})
 }
 if(activeStation){const [x,y]=screen(activeStation[3],activeStation[4]);dot(x,y,6,"#c75d25","white",2.5);label(activeStation[0],x,y-17,true,16)}
 const sel=selected(),selectedPlace=cityBy.get(sel)||prefBy.get(sel);
 if(selectedPlace){const [x,y]=screen(...anchor[sel]);label(selectedPlace.name||selectedPlace.zh,x,y,true,15)}
 if(high&&z>14)for(const p of pointIndex)if(p.station)label(p.title,p.x,p.y-12,false,12);
 const list=z<3?prefectures:citiesByPop;
 for(const p of list){
  if(z<1.2&&!["01","04","13","15","23","27","34","37","40","46"].includes(p.code.slice(3)))continue;
  if(p.code===sel||z>=3&&z<6&&p.pop2025<90000)continue;
  const [x,y]=screen(...anchor[p.code]);label(p.zh||p.name,x,y,false,z<1.25?12:13)
 }
 if(z<1.8){
  ctx.fillStyle="#65909c";ctx.font="italic 14px Georgia,serif";const [x,y]=screen(143.5,33.5);
  if(inScreen(x,y,-35))ctx.fillText("Pacific Ocean",x,y)
 }
}
const citiesByPop=[...cities].sort((a,b)=>b.pop2025-a.pop2025);
function hideTip(){$("placeTip").hidden=true}
function pickRegion(x,y){
 const [a,b]=trans.invert([x,y]);ctx.save();ctx.resetTransform();
 const g=shapes.find(g=>g.xmin<=a&&g.ymin<=b&&g.xmax>=a&&g.ymax>=b&&ctx.isPointInPath(g.path,a,b,"evenodd"));
 ctx.restore();return g
}
function closestPoint(x,y){
 let best,dist=65;
 for(const p of pointIndex){const d=(p.x-x)**2+(p.y-y)**2;if(d<dist){best=p;dist=d}}
 return best
}
regionCanvas.addEventListener("pointermove",e=>{
 if(e.buttons||e.pointerType==="touch")return;
 const x=e.offsetX,y=e.offsetY,d=closestPoint(x,y),g=d?null:pickRegion(x,y);
 if(!d&&!g){hideTip();regionCanvas.style.cursor="grab";return}
 regionCanvas.style.cursor="pointer";
 const tip=$("placeTip");tip.hidden=false;
 tip.innerHTML=`<b>${esc(d?d.title:g.p.pref_name+" · "+g.p.name)}</b><br><small>${esc(d?d.sub:rasters[base]?"普查人口 "+fmt(g.p.pop2025)+" 人":fmt(g.v)+" "+unit())}</small>`;
 tip.style.left=Math.max(5,Math.min(W-tip.offsetWidth-5,x+14))+"px";
 tip.style.top=Math.max(5,Math.min(H-tip.offsetHeight-8,y+12))+"px"
});
regionCanvas.onpointerleave=hideTip;
regionCanvas.onclick=e=>{
 const p=closestPoint(e.offsetX,e.offsetY);
 if(p?.station){selectStation(p.station);return}
 const g=pickRegion(e.offsetX,e.offsetY);if(g)selectArea(g.p.pref,base==="stat"&&level==="pref"?null:g.p.code,false)
};
regionCanvas.onkeydown=e=>{
 const fn={ArrowUp:()=>move(0,-70),ArrowDown:()=>move(0,70),ArrowLeft:()=>move(-70,0),ArrowRight:()=>move(70,0),"+":()=>scale(1.45),"=":()=>scale(1.45),"-":()=>scale(.69),Home:resetView}[e.key];
 if(fn){e.preventDefault();fn()}
};
function move(x,y){fly(...trans.invert([W/2+x,H/2+y]),trans.k)}
function scale(f){d3.select(regionCanvas).call(zoom.scaleBy,f)}
function resetView(){fly(137.9*correction,-37.7,homeK)}
$("zoomin").onclick=()=>scale(1.5);$("zoomout").onclick=()=>scale(1/1.5);$("resetView").onclick=resetView;$("focusView").onclick=()=>fitSelection();
async function acquireLayer(k){
 if(memo.has(k))return memo.get(k);
 const obtain=async()=>{
  await loadScript(k+".js");
  if(k.startsWith("rail")){
   const y=k.slice(4),d=globalThis["TRAIN"+y];
   trains[y]={stations:d.stations,paths:d.lines.map(l=>prepareShape({type:"MultiLineString",coordinates:l[2]}))};return
  }
  if(rasters[k]){
   const r=({topojp:()=>TOPOJP,slopejp:()=>SLOPEJP,popjp:()=>POPJP,landjp:()=>LANDJP})[k]();
   const image=new Image();image.src=r.url;await image.decode();rasterImages[k]={image,bounds:r.bounds};return
  }
  if(k==="quakes"){layers[k]=QUAKES.geo.features;return}
  const features=({rivers:()=>RIVERS,lakes:()=>LAKES,highways:()=>EXPRESSWAYS})[k]().features;
  layers[k]=features.map(f=>prepareShape(f.geometry))
 };
 const promise=obtain().catch(e=>{memo.delete(k);throw e});memo.set(k,promise);return promise
}
async function refreshOverlays(){
 const token=++overlayId,files=[],notes=[];
 const year=$("railYear").value;
 if(rasters[base])files.push(base);
 if($("showRail").checked||$("showStop").checked){files.push("rail"+year);notes.push(swatch(railColor,year+" 客运铁路"))}
 if($("showHighway").checked){files.push("highways");notes.push(swatch(roadColor,"2025 高速公路"))}
 if($("showWater").checked){files.push("rivers","lakes");notes.push(swatch("#237bb9","仅示意主要水系"))}
 if($("showQuakes").checked){files.push("quakes");notes.push(swatch("#c2532a","M≥5 历史地震"))}
 $("overlayText").innerHTML=notes.join("　");
 stage.setAttribute("aria-busy",true);if(files.some(k=>!memo.has(k)))showToast("正在读取本地图层…");
 schedule();
 try{
  await Promise.all(files.map(acquireLayer));if(token!==overlayId)return;showToast("");
  let info=[];
  if($("showStop").checked)info.push(fmt(trains[year].stations.length)+" 条站段记录，放大可见站名");
  if($("showQuakes").checked){
   const v=$("quakeYear").value,total=layers.quakes.filter(f=>v==="all"||String(f.properties.year)===v).length;
   info.push("USGS 共 "+total+" 条，按 UTC 年份，距日本概化边界约 100 公里内。震级类型混合，属于历史目录统计")
  }
  if(info.length)$("overlayText").innerHTML+="<div>"+esc(info.join("。"))+"</div>";
  schedule()
 }catch(e){showToast(e.message)}
 finally{if(token===overlayId)stage.setAttribute("aria-busy",false)}
}


function unit(){return base==="stat"?metric.unit:rasters[base]?.[2]||localTitles[base]?.[1]||""}
function paint(){
 base=$("baseLayer").value;
 const raster=rasters[base],stat=base==="stat",title=raster?raster[0]:stat?metric.name:localTitles[base][0];
 const per=raster?raster[1]:stat?metric.year+" · "+(level==="city"?"市区町村":"都道府县"):localTitles[base][2]+" · 国势调查";
 $("mapTitle").textContent=title;$("mapPeriod").textContent=per;
 $("layerUnit").textContent=unit();$("mapCredit").textContent=raster?raster[1].split(" · ")[0]:"";
 let legend="",annotation="";
 if(raster){
  if(base==="landjp")legend='<div class="flex">'+["农用地","森林","建筑与交通","内陆水域","其他陆地"].map((m,i)=>swatch(raster[3][i],m)).join("")+"</div>";
  else legend=band(raster[3],raster[4],raster[5]);
  annotation=esc(raster[6])+" "+link(JP.sources[spatialSource[base]].url,"数据来源");
  if(base==="landjp")annotation+="　"+download("jp_land_use.csv","分类面积")
 }else{
  const val=p=>stat?statValues.get(level==="pref"?p.code.slice(-2):p.code):p[base];
  const values=stat?domainValues:cities.map(val).filter(Number.isFinite);
  const diverge=base==="change_pct";
  colors=diverge?diverging:mainColors;
  const bins=diverge?d3.scaleThreshold([-12,-8,-4,0,3,8],colors):d3.scaleQuantile(values,colors);
  thresholds=diverge?bins.domain():bins.quantiles();
  for(let g of shapes){g.v=val(stat&&level==="pref"?prefBy.get(g.p.pref):g.p);g.fill=Number.isFinite(g.v)?bins(g.v):"#adb7bc"}
  const min=d3.min(values),max=d3.max(values);
  legend=band(colors,diverge?"低于 −12%":fmt(min,2),diverge?"≥ 8%":fmt(max,2))+`<div class="flex">${swatch("#adb7bc","缺值")}<span>${diverge?"固定分级":"分位分级"} · ${esc(unit())}</span></div>`;
  annotation=(stat?"资料由总务省统计局《统计看"+(level==="city"?"市区町村":"都道府县")+"》2026 年版整理。":"资料来自 2025 年正式国势调查。")+
    "级别分界为 "+thresholds.map(t=>fmt(t,2)).join(" / ")+"。分级按全国有效地区计算，重复分界表示并列。";
  if(base==="did_share")annotation+=" 人口集中地区未单列时保留空值。";
  if(base==="change_pct")annotation+=" 两期人口变化按 2025 年行政区域回列。"
 }
 $("jpLegend").innerHTML=legend;
 $("layerNote").innerHTML=annotation+" 经纬网按 36° 附近参考纬度等距展开，经度按固定比例缩放，比例尺近似取画面中点。拖动、滚轮或双指可移动和缩放。" ;
 showFacts();schedule();refreshOverlays()
}
function band(c,min,max){return `<div class="key-band">${c.map(x=>`<i style="background:${x}"></i>`).join("")}</div><div class="caption"><span>${esc(min)}</span><span>${esc(max)}</span></div>`}
function showFacts(){
 let code=selected(),city=cityBy.get(code),pref=prefBy.get($("prefPick").value),p=city||CENSUSPREF[pref.code];
 let info=[["普查总人口",fmt(p.pop2025)+" 人"],["2020 至 2025",signed(p.change_pct,"%")],["家庭户及其他住户",fmt(p.households)+" 户"],["65 岁及以上",pct(city?city.elderly_pct:pref.over65pct2025,2)],["人口集中地区",fmt(p.did_population)+" 人"]];
 if(city)info.push(["人口密度",fmt(p.density)+" 人/km²"]);
 const key=level==="pref"?pref.code.slice(-2):city?.code;
 const m=metric&&base==="stat"?metric:null;
 const v=m&&key?statValues.get(key):null;
 const old=PLACES.names[code]||[];
 $("mapFacts").innerHTML=`<h3>${esc(city?.name||pref.zh)}　<small>${esc(code)}</small></h3><small>${esc(city?pref.ja+" · "+(REGION.city.english[code]||""):pref.ja+" · "+pref.en)}</small>${m?`<div class="substat"><small>${esc(m.name)}　${esc(m.year)}</small><br>${key?`<strong>${fmt(v,5)}</strong> ${esc(m.unit)}<br>${link(JP.sources[m.source].url,"原表 "+m.column+" 列")}`:"选择市区町村查看本地值"}</div>`:""}<dl class="facts">${info.map(([k,v])=>`<div><dt>${k}</dt><dd>${v}</dd></div>`).join("")}</dl>${old.length?`<details><summary>历史地名对应 · ${old.length}</summary><small>${old.map(([id,n])=>esc(id+" "+n)).join("、")}</small></details>`:""}<details><summary>核对普查数据</summary><small>${city?link(JP.sources["pop25.xlsx"].url,"人口表 行 "+p.pop_row)+"　"+link(JP.sources["age25.xlsx"].url,"年龄表 行 "+p.age_row)+(p.did_row?"　"+link(JP.sources["did25.xlsx"].url,"集中地区表 行 "+p.did_row):""):"按全县 "+p.units+" 个统计单元加总。年龄比采用普查全国概要。"}<br>年龄不详者的调整方式见原表。</small></details>`
}
function selectArea(pref,city,fit=true){
 if(!prefBy.has(pref))return;
 $("prefPick").value=pref;
 $("cityPick").innerHTML=opt([["","只看全域"],...cities.filter(c=>c.pref===pref).map(c=>[c.code,c.name])],city||"");
 activeStation=null;$("stopInfo").innerHTML="";
 if(fit)fitSelection();showFacts();schedule();
 if(metric)renderLocal()
}
function selectStation(s){
 if(s[7]&&cityBy.has(s[7]))selectArea(cityBy.get(s[7]).pref,s[7],false);
 activeStation=s;$("showStop").checked=true;$("showRail").checked=true;
 $("stopInfo").innerHTML=`<hr><h3>${esc(s[0])} 站 · ${$("railYear").value}</h3><p>${esc(s[1])}　${esc(s[2])}</p><small>站码 ${esc(s[5]||"未列")}　站组 ${esc(s[6]||"未列")}<br>${s[7]?"站段中点按原始 N03 边界匹配。":"此站没有唯一的行政区匹配。"}　${link("https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N02-"+$("railYear").value+".html","N02")}</small>`;
 fly(...point([s[3],s[4]]),homeK*20);refreshOverlays()
}


function groups(){
 level=$("statLevel").value;
 const set=[...new Set(REGION[level].metrics.map(m=>m.group))];
 $("statGroup").innerHTML=opt([["全部","全部分类"],...set.map(x=>[x,x])],"全部");
 $("onlyPref").disabled=level==="pref";
 if(level==="pref")$("onlyPref").checked=false;
 findFields(false)
}
function findFields(paintMap=true){
 const q=norm($("metricFind").value),group=$("statGroup").value;
 const result=REGION[level].metrics.filter(m=>(group==="全部"||group===m.group)&&norm([m.name,m.ja,m.en,m.code,m.group].join(" ")).includes(q));
 if(!result.length){
  $("statField").innerHTML='<option value="">没有匹配的指标</option>';$("statField").disabled=true;
  $("fieldHelp").textContent="尝试其他语言或选择全部分类。";$("localTable").innerHTML='<p class="empty">没有匹配的指标。</p>';$("localCount").textContent="";$("pageControls").innerHTML="";$("localExport").disabled=true;$("showRank").disabled=true;
  if(base==="stat"){$("baseLayer").value="pop2025";paint()}return
 }
 $("localExport").disabled=$("showRank").disabled=$("statField").disabled=false;
 $("statField").innerHTML=opt(result.map(m=>[m.code,m.name+" · "+m.year+" · "+m.code]),result[0].code);selectField(paintMap)
}
function selectField(update=true){
 const r=REGION[level],i=r.metrics.findIndex(m=>m.code===$("statField").value);if(i<0)return;
 metric=r.metrics[i];
 statValues=new Map(r.keys.map(k=>[k,r.records[k][i]]));
 domainValues=[...statValues.values()].filter(Number.isFinite);
 $("fieldHelp").innerHTML=`<b>${esc(metric.ja)}</b>　${esc(metric.en)}<br>${esc(metric.year)}　·　${esc(metric.unit)}　·　${link(JP.sources[metric.source].url,"统计局原表 "+metric.column+" 列")}　${download("jp_regional_values.csv","行号与原始缺值标记")}`;
 $("baseLayer").querySelector('[value="stat"]').textContent="地区统计 · "+metric.name;
 if(update){$("baseLayer").value="stat";paint()}
 curPage=0;renderLocal()
}
function renderLocal(){
 if($("statField").disabled)return;
 const mode=$("rankOrder").value,filter=$("onlyPref").checked,pref=$("prefPick").value;
 listRows=REGION[level].keys.filter(k=>!filter||k.startsWith(pref.slice(-2))).map(k=>{
  const p=level==="city"?cityBy.get(k):prefBy.get("JP-"+k);
  return {key:k,id:p.code,name:level==="city"?p.pref_name+" · "+p.name:p.zh+" · "+p.ja,english:REGION[level].english[k],v:statValues.get(k)}
 });
 if(mode!=="code")listRows.sort((a,b)=>a.v==null?(b.v==null?0:1):b.v==null?-1:(mode==="asc"?1:-1)*(a.v-b.v));
 const valid=listRows.map(r=>r.v).filter(Number.isFinite);
 $("localCount").textContent=`${fmt(valid.length)} / ${fmt(listRows.length)} 地区有值　·　中位数 ${fmt(d3.median(valid),4)} ${metric.unit}`;
 const max=d3.max(valid,v=>Math.abs(v))||1,per=30,num=Math.max(1,Math.ceil(listRows.length/per));
 curPage=Math.min(Math.max(0,curPage),num-1);
 const visible=listRows.slice(curPage*per,(curPage+1)*per);
 $("localTable").innerHTML=`<table><thead><tr><th scope="col">代码</th><th scope="col">行政区</th><th scope="col">英文名称</th><th scope="col">${esc(metric.name)}　${esc(metric.unit)}</th><th scope="col">年份</th></tr></thead><tbody>${visible.map(r=>`<tr class="${r.id===selected()?'focus':''}"><td>${r.id}</td><th scope="row"><button data-area="${r.id}">${esc(r.name)} ↗</button></th><td>${esc(r.english)}</td><td class="bgbar"><i style="width:${Math.abs(r.v||0)/max*100}%"></i>${fmt(r.v,6)}</td><td>${esc(metric.year)}</td></tr>`).join("")}</tbody></table>`;
 $("pageControls").innerHTML=`<button data-page="0" ${curPage?"":"disabled"}>首页</button><button data-page="${curPage-1}" ${curPage?"":"disabled"}>上一页</button><span>${curPage+1} / ${num}</span><button data-page="${curPage+1}" ${curPage+1<num?"":"disabled"}>下一页</button><button data-page="${num-1}" ${curPage+1<num?"":"disabled"}>末页</button>`
}
function showTableMap(){$("baseLayer").value="stat";paint();stage.scrollIntoView({block:"center"})}
$("localExport").onclick=()=>saveCsv("JPN-"+metric.code.replace("#","")+".csv",["地区代码","地区","英文","指标","原始指标","年","值","单位","来源","列"],listRows.map(r=>[r.id,r.name,r.english,metric.name,metric.ja,metric.year,r.v,metric.unit,JP.sources[metric.source].url,metric.column]));
$("localTable").onclick=e=>{let id=e.target.closest("[data-area]")?.dataset.area;if(!id)return;let city=cityBy.get(id);selectArea(city?city.pref:id,city?.code);showTableMap()};
$("pageControls").onclick=e=>{if(e.target.dataset.page!=null){curPage=+e.target.dataset.page;renderLocal();$("localTable").scrollTop=0}};
$("statLevel").onchange=()=>{$("metricFind").value="";groups();$("baseLayer").value="stat";paint()};
$("statGroup").onchange=()=>findFields();$("metricFind").oninput=debounce(()=>findFields());
$("statField").onchange=()=>selectField();$("onlyPref").onchange=$("rankOrder").onchange=()=>{curPage=0;renderLocal()};
$("showRank").onclick=showTableMap;
function alias(q){return norm(q).replace(/东/g,"東").replace(/车/g,"車").replace(/岛/g,"島").replace(/横滨/g,"横浜").replace(/广/g,"広").replace(/站$/,"").replace(/駅$/,"")}
let searchVersion=0;
async function matchPlaces(jump=false){
 clearTimeout(queryTimer);
 const preferStation=/(駅|站|station)$/i.test($("placeQuery").value.trim());
 const q=alias($("placeQuery").value.replace(/station$/i,"")),version=++searchVersion;
 const results=$("matches");if(!q){results.hidden=true;return}
 const hits=[];
 function hit(v,desc,keys,action){if(keys.includes(q))hits.push({v,desc,priority:alias(v)===q||keys.startsWith(q)?0:1,action})}
 for(let p of prefectures)hit(p.zh,p.code+" · "+p.ja+" · "+p.en,norm([p.zh,p.ja,p.code,p.en].join("")),()=>selectArea(p.code,null));
 for(let [k,value] of cityAliases){let a=cityBy.get(k);hit(a.name,a.pref_name+" · "+k,value,()=>selectArea(a.pref,k))}
 const y=$("railYear").value;
 try{
  await acquireLayer("rail"+y);if(version!==searchVersion)return;
  const train=trains[y],ja=({tokyo:"東京",osaka:"大阪",kyoto:"京都",sapporo:"札幌",nagoya:"名古屋",sendai:"仙台",fukuoka:"福岡",hiroshima:"広島",yokohama:"横浜",kobe:"神戸"})[q]||q;
  for(let s of train.stations){
   if(!norm(s[0]+(s[5]||"")).includes(ja))continue;
   hits.push({v:s[0]+" 站",desc:y+" · "+s[1]+" · "+s[2],priority:norm(s[0])===ja?(preferStation?-2:.5):preferStation?-1:2,action:()=>selectStation(s)})
  }
 }catch(e){showToast(e.message)}
 searchHits=hits.sort((a,b)=>a.priority-b.priority).slice(0,32);
 if(jump&&searchHits.length){chooseHit(0);return}
 results.innerHTML=searchHits.map((h,i)=>`<button data-hit="${i}">${esc(h.v)}<small>${esc(h.desc)}</small></button>`).join("")||'<p class="empty">没有匹配。试用日文原名或五位地区代码。</p>';
 results.hidden=false
}
function chooseHit(i){const h=searchHits[i];if(h){clearTimeout(queryTimer);searchVersion++;$("matches").hidden=true;$("placeQuery").value=h.v;h.action()}}
let queryTimer;
$("placeQuery").oninput=()=>{clearTimeout(queryTimer);queryTimer=setTimeout(()=>matchPlaces(),180)};$("placeQuery").onkeydown=e=>{if(e.key==="Enter")matchPlaces(true);if(e.key==="Escape")$("matches").hidden=true};
$("matches").onclick=e=>chooseHit(+e.target.closest("[data-hit]")?.dataset.hit);$("findPlace").onclick=()=>matchPlaces(true);
document.addEventListener("click",e=>{if(!e.target.closest(".geo-search"))$("matches").hidden=true});


$("prefPick").onchange=()=>selectArea($("prefPick").value,null);
$("cityPick").onchange=()=>selectArea($("prefPick").value,$("cityPick").value);
$("baseLayer").onchange=()=>{if($("baseLayer").value==="stat"&&$("statField").disabled){$("metricFind").value="";findFields(false)}paint()};
selectMenu($("baseLayer"),[...Object.entries(localTitles).map(([k,v])=>[k,v[0]+" · "+v[2]]),...Object.entries(rasters).map(([k,v])=>[k,v[0]]),["stat","地区统计"]],params.get("layer")||"change_pct");
selectMenu($("prefPick"),prefectures.map(p=>[p.code,p.zh]),params.get("pref")||"JP-13");
selectMenu($("railYear"),years.map(y=>[y,y]),years.includes(+params.get("rail"))?params.get("rail"):2025);
selectMenu($("quakeYear"),[["all","五年"],...years.map(y=>[y,y])],"all");
$("statLevel").value=params.get("level")==="pref"?"pref":"city";
$("showRail").checked=params.has("rail");$("showStop").checked=params.has("stops");$("showHighway").checked=params.has("highway");$("showWater").checked=params.has("water");$("showQuakes").checked=params.has("quakes");
if(params.has("quakes")&&years.includes(+params.get("quakes")))$("quakeYear").value=params.get("quakes");
for(let id of ["showRail","showStop","showHighway","showWater","showQuakes","quakeYear","railYear"])$(id).onchange=()=>{
 if(id==="showStop"&&$("showStop").checked)$("showRail").checked=true;
 if(id==="showRail"&&!$("showRail").checked)$("showStop").checked=false;
 if(id==="railYear"||!$("showStop").checked){$("stopInfo").innerHTML="";activeStation=null}
 if(id==="railYear")$("showRail").checked=true;
 if(id==="quakeYear")$("showQuakes").checked=true;
 refreshOverlays()
};
$("regionLink").onclick=async()=>{
 const p={pref:$("prefPick").value,layer:base,level,field:metric.code};
 if($("cityPick").value)p.city=$("cityPick").value;
 for(let [k,key,v] of [["showRail","rail",$("railYear").value],["showStop","stops",1],["showHighway","highway",1],["showWater","water",1],["showQuakes","quakes",$("quakeYear").value]])if($(k).checked)p[key]=v;
 p.view=[...trans.invert([W/2,H/2]),trans.k/homeK].map(v=>v.toFixed(5)).join(",");
 const url=new URL(route("regions",p),location.href).href;
 try{await navigator.clipboard.writeText(url);showToast("视图链接已复制");setTimeout(()=>showToast(""),1900)}
 catch{overlay("视图链接",`<p>离线链接只适用于相同本地目录。</p><textarea rows="4" style="width:100%" aria-label="链接">${esc(url)}</textarea>`)}
};
$("islands").onclick=e=>{
 const k=e.target.dataset.island;if(!k)return;
 if(k==="all"){fly(138.5*correction,-33.2,Math.min((W-40)/(32.8*correction),(H-68)/26.8));return}
 if(k==="JP-47")selectArea(k,null);else selectArea(cityBy.get(k).pref,k)
};
resize();new ResizeObserver(resize).observe(stage);
groups();
if(REGION[level].metrics.some(m=>m.code===params.get("field"))){$("statField").value=params.get("field");selectField(false)}
const initialCity=cityBy.get(params.get("city"));
selectArea(initialCity?.pref||$("prefPick").value,initialCity?.code,!!initialCity||prefBy.has(params.get("pref")));
const view=(params.get("view")||"").split(",").map(Number);
if(view.length===3&&view.every(Number.isFinite)&&view[0]>90&&view[0]<130&&view[1]<-15&&view[1]>-50)fly(view[0],view[1],view[2]*homeK);
paint();

