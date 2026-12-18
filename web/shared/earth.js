"use strict";
// Geometry is clockwise for d3-geo. Exchange files use RFC 7946 winding.
const chunks=new Map(),pieces=new Map(),centers={};
const earthFeatures=world.features,globeShape={type:"Sphere"},graticule=d3.geoGraticule().step([15,15])();
for(const f of earthFeatures){
 const k=f.properties.id;
 if(!chunks.has(k)){chunks.set(k,[]);pieces.set(k,[])}
 chunks.get(k).push(f);
 for(const coords of (f.geometry.type==="Polygon"?[f.geometry.coordinates]:f.geometry.coordinates)){
  pieces.get(k).push({type:"Polygon",coordinates:coords})
 }
}
for(const [k,a] of pieces){
 a.sort((left,right)=>d3.geoArea(right)-d3.geoArea(left));centers[k]=d3.geoCentroid(a[0])
}
const overrides={JPN:[137.7,36.8],KOR:[127.86,36],PHL:[122.3,12.7],NZL:[173.2,-41.7],GBR:[-2.5,54.0],IDN:[118,-2.6],NOR:[9.9,62.55],USA:[-98.9,38.2],FRA:[2.4,46.7],ITA:[12.5,42.9]};
for(const [i,v] of Object.entries(overrides))if(chunks.has(i))centers[i]=v;
function locate(ll){
 if(!ll||!ll.every(Number.isFinite)||Math.abs(ll[1])>90||Math.abs(ll[0])>180)return;
 for(const f of earthFeatures)if(d3.geoContains(f,ll))return f.properties.id
}
let elevationPromise;
async function elevation(){
 if(!elevationPromise)elevationPromise=(async()=>{
  await loadScript("elevation.js");const img=new Image();img.src=ELEVATION.url;await img.decode();
  const buffer=document.createElement("canvas"),w=buffer.width=img.naturalWidth,h=buffer.height=img.naturalHeight;
  const context=buffer.getContext("2d",{willReadFrequently:true});context.drawImage(img,0,0);
  const pixels=context.getImageData(0,0,w,h).data;
  function offset(lon,lat){
   const x=((Math.floor(w*(lon+180)/360)%w)+w)%w,y=Math.max(0,Math.min(h-1,Math.floor(h*(90-lat)/180)));
   return (y*w+x)*4
  }
  return {pixels,w,h,offset,unit:ELEVATION.step}
 })().catch(e=>{elevationPromise=null;throw e});
 return elevationPromise
}
function shapeBadge(node,id){
 const c=centers[id],s={type:"FeatureCollection",features:chunks.get(id)},proj=d3.geoMercator().fitExtent([[13,8],[247,234]],s);
 node.innerHTML=`<path d="${d3.geoPath(proj)(s)}"/>`
}
// Both maps use eligible points for comparison metrics. Other global series remain readable.
function mappedPoint(id,k,mode){
 if(comparisonMetric(k))return strengthPoint(id,k,mode);
 const [year,value]=mode==="latest"?latestValue(id,k):[+mode,obs[id]?.[k]?.[mode]];
 return Number.isFinite(value)?{year,value,flag:flags[id]?.[k]?.[year]}:null;
}
function mappedSeries(id,k){
 const values=obs[id]?.[k]||{};
 if(!comparisonMetric(k))return values;
 return Object.fromEntries(Object.entries(values).filter(([y])=>!strengthExclusion(id,k,y)));
}
function shadeScale(k){
 const sample=Object.keys(obs).flatMap(id=>Object.values(mappedSeries(id,k))).sort((a,b)=>a-b);
 const cuts=[...new Set([.167,.333,.5,.667,.833].map(q=>d3.quantileSorted(sample,q)).filter(c=>c>sample[0]&&c<=sample.at(-1)))];
 const palette=["#24677a","#288888","#43ac92","#87cda1","#cddf94","#f8ce73"];
 const colors=Array.from({length:cuts.length+1},(_,i)=>palette[cuts.length?Math.round(i*5/cuts.length):3]);
 const scale=v=>Number.isFinite(v)?colors[d3.bisectRight(cuts,v)]:"#4d656c";
 return {sample,cuts,colors,scale}
}
function explanation(k,scale){
 const m=metrics[k],intervals=scale.cuts;
 let n=0;
 const list=scale.colors.map((c,i)=>{
  const low=i?intervals[i-1]:scale.sample[0],high=intervals[i]??scale.sample.at(-1),size=intervals[i]!=null?d3.bisectLeft(scale.sample,high):scale.sample.length;
  const count=size-n;n=size;return `<tr><td><span style="display:inline-block;background:${c};width:26px;height:12px"></span>　${i+1}</td><td>${fmt(low,6)}</td><td>${fmt(high,6)}${i<intervals.length?" 以下":"（含）"}</td><td>${fmt(count)}</td></tr>`
 }).join("");
 overlay("地图分级与覆盖",`<p>${esc(m.label)}　·　${esc(m.unit)}</p><p>从 当前收录年份全部 ${fmt(scale.sample.length)} 条有效观测计算约六等分的分位点。相同断点合并，所有年份使用同一色标。每级含下限，末级也含上限。颜色表示数值大小。</p><div class="table"><table><thead><tr><th>颜色</th><th>下限</th><th>上限</th><th>观测数</th></tr></thead><tbody>${list}</tbody></table></div><p class="note" style="margin-top:14px">灰色表示缺测或按比较口径排除。底图未收录的地区不会以周边统计值补齐。部分统计条目在此比例尺下没有单独图形，仍可按名称检索。${esc(m.source)}　·　${esc(k)}</p>`)
}
function mapDetails(target,id,key,year,pick,move,mode=year){
 const m=metrics[key],a=mappedSeries(id,key),v=a[year],p=PROFILES[id],catalogue=comparisonMetric(key);
 const cell=catalogue?strengthObservation(id,key,year):null;
 const flag=cell?.flag||flags[id]?.[key]?.[year];
 const av=Object.keys(a).sort(),sy=av.at(-1),sv=a[sy];
 const trend=av.length>1?av[0]+"–"+sy+"　"+deltaText(a[av[0]],sv,m.unit):av.length?"单年有值":"未收录该指标";
 const choices=["SP.POP.TOTL","NY.GDP.PCAP.KD","IT.NET.USER.ZS","SH.H2O.BASW.ZS","SP.DYN.LE00.IN","NV.IND.MANF.ZS"].filter(k=>k!==key&&mappedPoint(id,k,mode)).slice(0,3);
 const context={m:key,...(mode==="latest"?{}:{y:year})};
 const linkStudy=route("profile",{id,...context,...(!catalogue?{view:"global"}:{})}),selects=[id,...["JPN","USA","KOR","PHL","ISR"].filter(i=>i!==id)].slice(0,5);
 const compare=route("compare",{ids:selects.join(","),m:key,y:year});
 $("mainNav").querySelector('[href^="profile.html"]').href=linkStudy;
 $("mainNav").querySelector('[href^="compare.html"]').href=compare;
 $("mainNav").querySelector('[href^="rankings.html"]').href=route("rankings",{...context,focus:id});
 target.innerHTML=`<div class="brief">
 <div class="eyebrow">${id}　/　${p?"本国专题":"国家与地区"}</div><div class="selected-heading"><h2>${esc(ent[id][0])}</h2><button id="focusMap" ${centers[id]?"":"disabled"}>${centers[id]?"定位":"无轮廓"}</button></div>
 <p class="note" dir="auto">${esc([...new Set(ent[id].slice(1,3))].join("　·　"))}</p>
 <div class="selected-v"><span class="note">${year} · ${esc(m.source)} · ${esc(m.label)} / ${esc(m.unit)}</span>
 <div class="stat"><button class="link" id="mapProof">${v==null?(cell?.reason?"按口径排除":"本年缺测"):fmt(v,3)}${flag?"<sup>注</sup>":""}</button></div>
 ${!catalogue?'<p class="note">原始观测 · 此指标未纳入国家比较与排名。</p>':""}
 ${cell?.reason?`<p class="note">${esc(cell.reason)}</p>`:""}${reviewHtml(id,key,year)}
 <p class="note">${v==null&&sy?`最近有值　${sy} 年 · ${compact(sv)} ${esc(m.unit)}`:esc(trend)}</p></div>
 ${sy?`<figure class="selection-chart">${chart(years.map(y=>[y,a[y]]),{unit:m.unit,width:425,height:173,desc:ent[id][0]+m.label,bar:Object.values(a).some(n=>n<0),precision:2})}</figure>`:"<p class='note'>当前条目在本序列没有可比观测。可切换指标或打开资料目录。</p>"}</div>
 <div class="brief-more">${choices.length?`<dl>${choices.map(k=>{const {year:y,value:v}=mappedPoint(id,k,mode);return `<div><dt><button class="link" data-key="${k}">${esc(metrics[k].label)}</button><small>${y}</small></dt><dd title="${esc(metrics[k].unit)}">${compact(v,1)}${metrics[k].unit==="%"?"%":k==="NY.GDP.PCAP.KD"?" 美元":metrics[k].unit==="年"?" 年":""}</dd></div>`}).join("")}</dl>`:""}
 <div class="cta"><a class="btn primary" href="${linkStudy}">${esc(ent[id][0])}档案${p?" · "+p.count+" 项指标":""}　→</a><div><a class="btn" href="${compare}">${catalogue?"同年比较":"比较适用范围"}</a>
 <a class="btn" href="${route(location.pathname.endsWith("globe.html")?"world":"globe",{id,m:key,y:year,focus:1})}">${location.pathname.endsWith("globe.html")?"世界地图":"三维地球"}</a>
 ${id!=="CHI"?`<a class="btn" href="${route("districts",{id})}">地区地图</a>`:""}</div></div></div>`;
 $("mapProof").onclick=()=>proof(key,id,year);$("focusMap").onclick=move;
 all("[data-key]",target).forEach(b=>b.onclick=()=>pick(b.dataset.key))
}

