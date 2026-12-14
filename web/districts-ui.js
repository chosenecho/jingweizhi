"use strict";
mount("districts");
const geoData=DISTRICTS;
const regionGroups=d3.group(geoData.items,d=>d.entity);
const atlasId=regionGroups.has(currentCode)?currentCode:"JPN";
const regions=regionGroups.get(atlasId),[displayName,english,native]=ent[atlasId];
const officialRows=geoData.official[atlasId]||[],modelReceipt=geoData.coverage[atlasId]||{};
const allYears=[2020,...years,2026],setOfYears=list=>[...new Set(list)].sort();
const byID=Object.fromEntries(regions.map(d=>[d.uid,d]));
const canvas=$("admCanvas"),ctx=canvas.getContext("2d");
const state={v:null,y:null,selected:null,items:[],exports:[]};
const formats={official:["官方地区人口","人"],wp:["格网人口估计","人"],density:["格网人口密度","人 / km²"],growth:["格网人口变化","%"],road:["公路图面长度","公里"],rail:["铁路图面长度","公里"],land:["制图面积","km²"]};
const offered=Object.keys(formats).filter(k=>k==="official"?officialRows.length:k==="wp"||k==="density"?Object.values(modelReceipt).some(a=>a[2]>0):k==="growth"?modelReceipt[2025]&&(modelReceipt[2020]||modelReceipt[2021]):true);
const fixed=k=>["land","road","rail"].includes(k);
const yearKeys=k=>k==="official"?setOfYears(officialRows.map(r=>r.year)):k==="growth"?[2020,2021].filter(y=>modelReceipt[y]):fixed(k)?[0]:Object.keys(modelReceipt).map(Number).sort();
$("admName").textContent=displayName+" · 地区地图";document.title=$("admName").textContent+" · 经纬志";
$("admCode").textContent=atlasId+"　/　"+[...new Set([english,native])].join("　·　");
suggest("admSearch",id=>location.href=route("districts",{id}),{label:"切换国家或地区",list:()=>favorites.filter(i=>regionGroups.has(i))});
selectMenu($("var"),offered.map(k=>[k,formats[k][0]]),params.get("view")||offered[0]);
const quantColors=["#c5e9df","#87cdbb","#44a68d","#187764","#064740"],signedColors=["#99441b","#d38346","#eddcc2","#87cdbb","#187764"];
const absent="#c2ccd0";
let W,H,D,projection,paths=new Map(),centroids=[],transform=d3.zoomIdentity,colors,activeDict,renderQueued=false;
function scaleColors(){
 const data=state.items.map(r=>r.value).filter(Number.isFinite).sort(d3.ascending),legend=$("admScale");
 let keys=[],palette=quantColors,labels=[];
 if(state.v==="growth"){keys=[-5,0,5,10];palette=signedColors;labels=["< −5%","−5 至 <0%","0 至 <5%","5 至 <10%","≥ 10%"]}
 else if(data.length){
  keys=[...new Set([.2,.4,.6,.8].map(p=>d3.quantileSorted(data,p)).filter(t=>t>data[0]))];
  palette=Array.from({length:keys.length+1},(_,i)=>quantColors[keys.length?Math.round(4*i/keys.length):3]);
  labels=palette.map((_,i)=>keys.length?(i===0?"< "+plotNumber(keys[0],2):"≥ "+plotNumber(keys[i-1],2)):formats[state.v][0])
 }
 const scale=d3.scaleThreshold().domain(keys).range(palette);
 colors=v=>Number.isFinite(v)?scale(v):absent;
 const chip=(c,t)=>`<span><i style="background:${c}"></i>${esc(t)}</span>`;
 legend.innerHTML=labels.map((s,i)=>chip(palette[i],s)).join("")+chip(absent,"无值")
}
const gp=d=>({type:"Feature",properties:{uid:d.uid},geometry:DISTRICT_SHAPES[d.uid]});
const geoSet=members=>({type:"FeatureCollection",features:members.map(uid=>gp(byID[uid]))});
const allShapes=geoSet(regions.map(r=>r.uid));
const largestPolygon=allShapes.features.flatMap(f=>f.geometry.type==="MultiPolygon"?f.geometry.coordinates.map(c=>({type:"Polygon",coordinates:c})):[f.geometry]).sort((a,b)=>d3.geoArea(b)-d3.geoArea(a))[0];
const [lon0,lat0]=d3.geoCentroid(largestPolygon);
function resize(){
 const b=$("admFrame").getBoundingClientRect(),w=Math.round(b.width),h=Math.round(b.height);if(w<10||h<10||w===W&&h===H)return;
 W=w;H=h;D=Math.min(devicePixelRatio||1,2);canvas.width=Math.round(w*D);canvas.height=Math.round(h*D);
 projection=d3.geoAzimuthalEqualArea().rotate([-lon0,-lat0]).precision(.25).fitExtent([[16,13],[W-23,H-18]],allShapes);
 const path=d3.geoPath(projection);paths.clear();
 allShapes.features.forEach(f=>{const d=path(f);if(d)paths.set(f.properties.uid,new Path2D(d))});
 centroids=allShapes.features.map(f=>[f.properties.uid,path.area(f),...path.centroid(f)]).filter(a=>a.every((v,i)=>i===0||Number.isFinite(v))).sort((a,b)=>b[1]-a[1]);
 d3.select(canvas).call(zoom.transform,d3.zoomIdentity);paint()
}
function queue(){if(!renderQueued){renderQueued=true;requestAnimationFrame(()=>{renderQueued=false;paint()})}}
function paint(){
 if(!activeDict||!W)return;
 ctx.setTransform(D,0,0,D,0,0);ctx.clearRect(0,0,W,H);
 ctx.translate(transform.x,transform.y);ctx.scale(transform.k,transform.k);ctx.lineJoin="round";
 for(const [uid,path] of paths){
  const r=activeDict[uid];ctx.fillStyle=colors(r?.value);ctx.fill(path);
  ctx.strokeStyle="#fcfdf6";ctx.lineWidth=.82/transform.k;ctx.stroke(path)
 }
 const selected=state.items.find(r=>r.code===state.selected);
 if(selected){
  for(const uid of selected.members){const p=paths.get(uid);if(!p)continue;
   ctx.strokeStyle="#5d340f";ctx.lineWidth=3.1/transform.k;ctx.stroke(p);ctx.strokeStyle="#ffbe64";ctx.lineWidth=1.75/transform.k;ctx.stroke(p)
  }
 }
 const blocks=[],seen=new Set();ctx.setTransform(D,0,0,D,0,0);ctx.font="600 12px Microsoft YaHei, sans-serif";ctx.textAlign="center";ctx.textBaseline="middle";
 for(const [key,area,x,y] of centroids){
  const item=activeDict[key];if(!item||seen.has(item.code)||area*transform.k*transform.k<1180)continue;
  const [cx,cy]=transform.apply([x,y]),s=item.name.split(" · ")[0],w=ctx.measureText(s).width;
  if(cx<w/2+6||cx>W-w/2-8||cy<12||cy>H-12||(cx>W-80&&cy>H-161)||blocks.some(([a,b,c])=>Math.abs(cx-a)<(w+c)/2+8&&Math.abs(cy-b)<20))continue;
  if(!paths.has(key)||!ctx.isPointInPath(paths.get(key),x*D,y*D))continue;
  blocks.push([cx,cy,w]);seen.add(item.code);
  ctx.strokeStyle="#fffff8ec";ctx.lineWidth=3.1;ctx.strokeText(s,cx,cy);ctx.fillStyle="#103b3a";ctx.fillText(s,cx,cy)
 }
}
function at(x,y){
 const [a,b]=transform.invert([x,y]);
 ctx.save();ctx.setTransform(1,0,0,1,0,0);let match=null;
 for(const [uid,path] of paths)if(ctx.isPointInPath(path,a,b)){match=activeDict[uid];break}
 ctx.restore();return match
}
const zoom=d3.zoom().scaleExtent([1,160]).on("zoom",ev=>{transform=ev.transform;$("admTip").hidden=true;queue()});
d3.select(canvas).call(zoom).on("dblclick.zoom",null);
function focusArea(){
 const row=state.items.find(r=>r.code===state.selected);if(!row||!projection)return;
 const [[x1,y1],[x2,y2]]=d3.geoPath(projection).bounds(geoSet(row.members)),z=Math.min(160,Math.max(1,.72*Math.min(W/(x2-x1),H/(y2-y1))));
 const t=d3.zoomIdentity.translate(W/2,H/2).scale(z).translate(-(x1+x2)/2,-(y1+y2)/2);
 d3.select(canvas).call(zoom.transform,t)
}
$("zoomRegion").onclick=focusArea;
$("fitAll").onclick=()=>$("home").click();
$("coreZoom").onclick=()=>{
 const shapes=allShapes.features.flatMap(f=>f.geometry.type==="MultiPolygon"?f.geometry.coordinates.map(c=>({type:"Polygon",coordinates:c})):[f.geometry]).sort((a,b)=>d3.geoArea(b)-d3.geoArea(a));
 let cutoff=.94*d3.sum(shapes,p=>d3.geoArea(p)),selected=[];
 for(const s of shapes){selected.push({type:"Feature",geometry:s});cutoff-=d3.geoArea(s);if(cutoff<=0)break}
 const [[x1,y1],[x2,y2]]=d3.geoPath(projection).bounds({type:"FeatureCollection",features:selected});
 const z=Math.min(120,Math.max(1,.91*Math.min(W/(x2-x1),H/(y2-y1))));
 d3.select(canvas).call(zoom.transform,d3.zoomIdentity.translate(W/2,H/2).scale(z).translate(-(x1+x2)/2,-(y1+y2)/2))
};
$("more").onclick=()=>d3.select(canvas).call(zoom.scaleBy,1.65);
$("less").onclick=()=>d3.select(canvas).call(zoom.scaleBy,1/1.65);
$("home").onclick=()=>d3.select(canvas).call(zoom.transform,d3.zoomIdentity);
canvas.onkeydown=e=>{
 const key=e.key,dx=key==="ArrowLeft"?35:key==="ArrowRight"?-35:0,dy=key==="ArrowUp"?35:key==="ArrowDown"?-35:0;
 if(dx||dy)d3.select(canvas).call(zoom.translateBy,dx/transform.k,dy/transform.k);
 else if(key==="="||key==="+")$("more").click();else if(key==="-")$("less").click();else if(key==="Home")$("home").click();else return;
 e.preventDefault()
};
canvas.onpointerleave=()=>$("admTip").hidden=true;
canvas.onpointermove=e=>{
 if(e.buttons||e.pointerType==="touch")return;
 const r=at(e.offsetX,e.offsetY),t=$("admTip");t.hidden=!r;
 if(!r)return;
 t.innerHTML=`<b>${esc(r.name)}</b>${valueText(r.value)}`;
 t.style.left=Math.max(4,Math.min(W-t.offsetWidth-5,e.offsetX+14))+"px";
 t.style.top=(e.offsetY<t.offsetHeight+15?e.offsetY+13:e.offsetY-t.offsetHeight-8)+"px"
};
canvas.onclick=e=>{const r=at(e.offsetX,e.offsetY);if(r)pickArea(r.code)};

function measure(uid,v,y){
 const r=byID[uid],obs=geoData.wp[uid]||{};
 if(v==="land")return r.map_km2;
 if(v==="road"||v==="rail")return r[v+"_map_km"];
 if(v==="wp")return obs[y]??null;
 if(v==="growth")return diff(obs[2025],obs[y]);
 if(v==="density")return obs[y]!=null&&r.map_km2>0?obs[y]/r.map_km2:null;
 return null
}
function valueText(n,unit=true){
 if(!Number.isFinite(n))return "未收录";
 const digits=state.v==="official"?0:state.v==="wp"&&n>=1?0:n<1&&n>0?4:2;
 return (state.v==="growth"?signed(n,"",2):fmt(n,digits))+(unit?" "+formats[state.v][1]:"")
}
function historyOf(r){
 if(state.v==="official"){
  const rows=officialRows.filter(x=>x.code===r.code||x.members.length===1&&r.members.length===1&&x.members[0]===r.members[0]);
  const keys=setOfYears(officialRows.map(x=>x.year));
  return keys.map(y=>[y,rows.find(x=>x.year===y)?.population])
 }
 return allYears.map(y=>[y,measure(r.code,state.v==="density"?"density":"wp",y)])
}
function notice(r){
 if(state.v==="official")return r.note;
 if(fixed(state.v))return state.v==="land"?"图形面积按 WGS 84 椭球面计算，未扣除内部水体。":"按底图裁切的线长，仅说明制图收录情况。同一条线可能穿过多个分区。";
 return state.v==="growth"?"使用同一版边界和两期有效格网估计计算累计变化，分母为起始年人口。":"WorldPop R2025A v1，联合国调整版 1 公里约束格网。按格网中心归属，空缺不补零。"
}
function trace(r){
 let files=state.v==="official"?[r.source]:["jp/pref"];
 if(state.v==="road")files.push("10m_roads");
 if(state.v==="rail")files.push("10m_railroads");
 if(!fixed(state.v)&&state.v!=="official"){
  const ys=state.v==="growth"?[state.y,2025]:[state.y];files=ys.map(y=>modelReceipt[y]?.[0]).filter(Boolean).concat(files)
 }
 const sources=files.map(k=>{
  const o=geoData.sources[k];if(!o)return "";
  return `<article><h3>${esc(o.org)}</h3><p>${link(o.url,k)}</p><small>${o.retrieved?"采集于 "+esc(o.retrieved.slice(0,10)):"人工核读，未缓存原件"}</small>${o.sha256?`<p><code>${esc(o.sha256)}</code></p>`:""}</article>`
 }).join("");
 let components="";
 if(state.v==="official"&&["USA","PRI"].includes(atlasId)){
  const a=geoData.us.find(t=>t[0]===r.members[0]&&t[3]===r.year);
  if(a)components=`<h3>人口变动分量 · 人</h3><p>${r.year===2020?"2020 年 4 月至 7 月":"上年 7 月至本年 7 月"}</p>${facts(["出生","死亡","国际净迁入","境内净迁入","净迁入合计","统计残差"].map((n,i)=>[n,fmt(a[5+i])]))}`
 }
 return overlay(r.name,`<p>${esc(r.as_of||$("stamp").selectedOptions[0].text)} · ${valueText(r.value)}</p><p>${esc(notice(r))}</p>
 ${r.locator?`<p><b>原表位置</b>　${esc(r.locator)}</p>`:""}${components}${sources}
 <p>本项对应 ${r.members.length} 个制图单元。${r.members.map(k=>esc(byID[k].zh)+" ("+esc(k)+")").join("、")}。</p><a href="guide.html#terms">署名与许可 →</a>`)
}
function facts(rows){return `<dl class="facts">${rows.map(([s,v])=>`<div><dt>${esc(s)}</dt><dd>${esc(v)}</dd></div>`).join("")}</dl>`}
function pickArea(k){
 const r=state.items.find(x=>x.code===k);if(!r)return;state.selected=r.code;$("place").value=r.code;
 const is=state.v==="official",u=byID[r.members[0]],single=r.members.length===1;
 const series=fixed(state.v)?[]:historyOf(r),n=series.filter(x=>Number.isFinite(x[1])).length;
 const label=is?r.scope:formats[state.v][0],subtitle=is?r.as_of:fixed(state.v)?"固定制图底版":$("stamp").selectedOptions[0].text;
 const unit=state.v==="density"?"人 / km²":"人";
 const d=series.length>1&&n>1?chart(series,{width:405,height:187,unit,precision:state.v==="density"?2:0,desc:r.name,bar:atlasId==="ISR"&&is}):"";
 let extra=[];
 if(is&&atlasId==="KOR")extra=[["0–19 岁",fmt(r.extra.age_0_19)],["20–59 岁",fmt(r.extra.age_20_59)],["60 岁及以上",fmt(r.extra.age_60_plus)]];
 else if(is&&["USA","PRI"].includes(atlasId)){
  const a=geoData.us.find(x=>x[0]===u.uid&&x[3]===r.year);
  if(a)extra=[["出生 / 死亡",fmt(a[5])+" / "+fmt(a[6])],["净迁入合计",signed(a[9]," 人",0)]]
 }else if(single){
  extra=[["图形面积",fmt(u.map_km2,2)+" km²"],["公路图面",u.road_map_km?fmt(u.road_map_km,1)+" km":"未收录"],["铁路图面",u.rail_map_km?fmt(u.rail_map_km,1)+" km":"未收录"]]
 }
 const locality=single?[...new Set([u.local,u.name_en].filter(z=>z&&z!==r.name))].join(" / "):r.members.length+" 个底图单元";
 $("admFacts").innerHTML=`<div class="eyebrow">${esc(is?r.code:u.source_code||r.code)}　/　${esc(subtitle)}</div>
 <h2 dir="auto">${esc(r.name)}</h2><p class="note" dir="auto">${esc(locality)}</p>
 <span class="stat">${valueText(r.value,false)}<small>${Number.isFinite(r.value)?formats[state.v][1]:""}</small></span>
 <p class="note">${esc(label)}${state.v==="growth"?" · 下图为逐年估计人数":""}</p>${d}${facts(extra)}
 <div class="controls"><button class="primary" id="sourceDetail">查看出处与口径</button><a href="profile.html?id=${atlasId}">国家档案 →</a></div>`;
 $("sourceDetail").onclick=()=>trace(r);
 all("[data-show]").forEach(n=>n.closest("tr").classList.toggle("focus",n.dataset.show===k));
 paint()
}
function seriesTable(){
 const term=norm($("seekRegion").value),order=$("order").value,o=state.v==="official";
 let data=state.items.filter(r=>norm([r.code,r.name,...r.aliases].join(" ")).includes(term));
 if(order!=="name")data.sort((a,b)=>Number.isFinite(a.value)&&Number.isFinite(b.value)?(a.value-b.value)*(order==="asc"?1:-1):Number.isFinite(a.value)?-1:Number.isFinite(b.value)?1:0);
 $("results").textContent=`${data.length} / ${state.items.length} 项 · ${fmt(data.filter(r=>Number.isFinite(r.value)).length)} 项有值`;
 let labels=fixed(state.v)?[]:o?setOfYears(officialRows.map(r=>r.year)):allYears;
 const cols=["地区",o?"统计代码":"图形 ID","选定值 · "+formats[state.v][1],...labels.map(y=>String(y)+(o||state.v==="density"?"":" 人"))];
 const vals=data.map(r=>{
  const line=labels.length?historyOf(r):[];
  return [r.name,r.code,r.value,...line.map(r=>r[1])]
 });
 $("regionalTable").innerHTML=`<table class="freeze"><thead><tr>${cols.map(t=>`<th scope="col">${esc(t)}</th>`).join("")}</tr></thead><tbody>${vals.map(a=>`<tr class="${a[1]===state.selected?"focus":""}"><th scope="row"><button data-show="${esc(a[1])}">${esc(a[0])}</button></th><td class="local">${esc(a[1])}</td><td><b>${valueText(a[2],false)}</b></td>${a.slice(3).map(n=>`<td>${fmt(n,state.v==="density"?2:0)}</td>`).join("")}</tr>`).join("")||`<tr><td colspan="${cols.length}">没有匹配的地区。</td></tr>`}</tbody></table>`;
 $("regionalTable").scrollTop=0;
 $("tableNote").textContent=o?"点地区名查看原表。各列对应原发布期，年份间的区划和统计口径可能变化。":fixed(state.v)?"图形 ID 对应地区数据中的 uid，图面长度按折线计算。":"模型结果保留小数后计算。网页按显示精度取整，2026 年为预测。";
 $("exportAdm").disabled=!vals.length;
 $("exportAdm").onclick=()=>saveCsv([atlasId,state.v,state.y].join("-")+".csv",["国家代码","图层","选择期",...cols,"制图单元","来源编号","说明"],vals.map((a,i)=>[atlasId,formats[state.v][0],$("stamp").selectedOptions[0].text,...a,data[i].members.join("|"),o?data[i].source:fixed(state.v)?"Natural Earth":modelReceipt[state.y]?.[0],notice(data[i])]))
}

function describe(){
 const annual=!fixed(state.v),official=state.v==="official",change=state.v==="growth";
 $("origin").textContent=official?"本国统计　/　保留原分区与时点":annual?"WORLDPOP　/　R2025A · 1 km · UN adjusted":"NATURAL EARTH　/　1∶1000 万";
 let ctx=notice(state.items[0]);
 if(official&&atlasId==="KOR"&&state.y===2026)ctx+="全南和光州在本期合并列示，两处图形指向同一条官方记录。";
 if(annual&&!official)ctx+=" 2026 年为模型预测，其他年份也属于空间估计。";
 if(!annual)ctx+=" 区内颜色按当前样本的分位点分组。";
 $("explain").textContent=ctx;
 $("districtLinks").innerHTML=(official?download("official_region.csv","官方分区表")+"　"+download("subregion_links.csv","分区对应表"):annual?download("district_estimate.csv","格网估计表")+"　"+download("district_coverage.csv","匹配检查表"):download("district.csv","图面统计表"))+`　${download("district_source.csv","来源表")}　${atlasId==="JPN"?'<a href="regions.html">日本详图 →</a>':""}${["USA","PRI"].includes(atlasId)?download("us_components.csv","人口变动分量"):""}`;
 if(official||!annual){
  $("match").innerHTML=`<b>${state.items.length} 个${official?"统计分区":"制图单元"}</b><p>${regions.length} 个有名底图单元</p><p class="note">${official?"统计分区可能组合多个图形。分区合计不一定等于全国总数，详情见选区出处。":"线长为区域内裁切值，不同制图层级不能相加。"}</p>`;
  return
 }
 const ys=change?[state.y,2025]:[state.y];
 $("match").innerHTML=ys.map(y=>{
  const r=modelReceipt[y],low=r[4]==null||r[4]<90;
  return `<b class="${low?"poor":""}">${y}　匹配 ${pct(r[4],2)}</b><p>未分配约 ${fmt(r[3],0)} 人</p><p class="note">${r[7]} / ${r[8]} 区有正值格网。${low?"匹配偏低，勿用分区和替代全国数。":""}</p>`
 }).join("")
}
function updateRows(){
 const v=state.v,y=state.y=+$("stamp").value;
 const previous=state.items.find(r=>r.code===state.selected)?.members[0];
 let rows=v==="official"?officialRows.filter(r=>r.year===y).map(r=>({...r,value:r.population,aliases:r.members.flatMap(k=>{const b=byID[k];return [k,b.name_en,b.zh,b.local,b.source_code]})})):
 regions.map(r=>({code:r.uid,name:r.zh,members:[r.uid],aliases:[r.source_code,r.name_en,r.local],value:measure(r.uid,v,y)}));
 rows.sort((a,b)=>collator.compare(a.name,b.name)||a.code.localeCompare(b.code));
 state.items=rows;activeDict=Object.fromEntries(rows.flatMap(r=>r.members.map(k=>[k,r])));
 const item=activeDict[previous]||rows.find(r=>r.code===params.get("area"))||rows.filter(r=>Number.isFinite(r.value)).sort((a,b)=>b.value-a.value)[0]||rows[0];
 selectMenu($("place"),rows.map(r=>[r.code,r.name+" · "+r.code]),item.code);
 $("admTitle").textContent=formats[v][0]+"　"+$("stamp").selectedOptions[0].text;
 $("unit").textContent=formats[v][1]+(v==="growth"?"　/　累计":"　/　区内分位");
 $("listHeading").textContent=displayName+" · 地区明细";
 scaleColors();pickArea(item.code);seriesTable();describe()
}
function updateLayers(initial=false){
 const k=state.v=$("var").value,keys=yearKeys(k);
 const value=initial&&keys.includes(+params.get("y"))?+params.get("y"):keys.includes(state.y)?state.y:keys.includes(2025)?2025:keys.at(-1);
 selectMenu($("stamp"),keys.map(y=>[y,k==="growth"?y+"–2025":!y?"固定底图":k==="official"?(atlasId==="KOR"&&y===2026?"2026.11":y):y===2026?"2026 预测":y]),value);
 $("stamp").disabled=fixed(k)||keys.length<2;$("seekRegion").value="";updateRows()
}
$("var").onchange=()=>updateLayers();$("stamp").onchange=updateRows;$("place").onchange=()=>pickArea($("place").value);
$("order").onchange=seriesTable;$("seekRegion").oninput=debounce(seriesTable,75);
$("regionalTable").onclick=e=>{const b=e.target.closest("button[data-show]");if(b){pickArea(b.dataset.show);$("admFrame").scrollIntoView({block:"center"});focusArea()}};
updateLayers(true);resize();new ResizeObserver(resize).observe($("admFrame"));

