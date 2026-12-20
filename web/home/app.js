const mapKeys=["id","m","y","layers","layerOrder","country","object","q","spatial","bbox","mapCenter","mapZoom","mapProjection","preset","focus","position","recordYear","capacityMin","capacityMax","recordStatus","opacity","mapOrigin","baseLayers","layerOpacity","geometryRelation","mapAnchors"];
if(mapKeys.some(key=>new URLSearchParams(location.search).has(key)))location.replace("world.html"+location.search+location.hash);
else initHome();

function initHome(){
 const {ent,geo}=WORLD_DATA;
 const labels={
  "South Asia":"南亚","East Asia & Pacific":"东亚与太平洋",
  "Middle East, North Africa, Afghanistan & Pakistan":"中东、北非、阿富汗与巴基斯坦",
  "Latin America & Caribbean":"拉丁美洲与加勒比","North America":"北美",
  "Sub-Saharan Africa":"撒哈拉以南非洲","Europe & Central Asia":"欧洲与中亚"
 };
 const get=id=>document.getElementById(id);
 const input=get("findCountry"),region=get("findRegion"),list=get("countryList");
 const area=id=>labels[geo[id]?.[1]?.trim()]||"未分组";
 const norm=v=>String(v||"").normalize("NFKC").toLowerCase().replace(/[\s·.-]/g,"");
 const ids=Object.keys(ent).sort((a,b)=>ent[a][0].localeCompare(ent[b][0],"zh-CN"));
 const aliases=new Map(ids.map(id=>[id,[id,...ent[id]].map(norm)]));
 for(const [id,name] of atlasAliases)aliases.get(id)?.push(norm(name));
 for(const name of new Set(ids.map(area)))region.add(new Option(name,name));
 const features=world.features.filter(f=>aliases.has(f.properties.id));
 const projection=d3.geoEqualEarth().fitExtent([[5,6],[595,306]],{type:"Sphere"});
 const path=d3.geoPath(projection),shapes=d3.group(features,f=>f.properties.id);
 const map=d3.select("#homeMap");
 map.append("path").attr("d",path({type:"Sphere"})).attr("fill","#e0eeeb");
 const href=id=>"profile.html?id="+id;
 const tiles=map.selectAll("a").data([...shapes]).join("a")
  .attr("href",([id])=>href(id)).attr("tabindex",-1)
  .attr("aria-label",([id])=>ent[id][0])
  .on("mouseenter",(_, [id])=>get("homeHint").textContent=ent[id][0]+" · "+id)
  .on("mouseleave",()=>get("homeHint").textContent="在地图上选择国家或地区");
 tiles.append("path").attr("d",([,parts])=>parts.map(path).join(""));
 function card(id){
  const a=document.createElement("a");
  a.href=href(id);
  const parts=shapes.get(id);
  if(parts){
   const feature={type:"FeatureCollection",features:parts};
   const mini=d3.geoPath(d3.geoMercator().fitExtent([[2,2],[48,36]],feature));
   d3.select(a).append("svg").attr("viewBox","0 0 50 38").attr("aria-hidden",true)
    .append("path").attr("d",mini(feature));
  }
  const text=document.createElement("span"),sub=document.createElement("small");
  text.textContent=ent[id][0];sub.textContent=id+" · "+area(id);
  text.append(sub);a.append(text);return a;
 }
 let matches=[];
 function more(){
  const start=list.childElementCount;
  list.append(...matches.slice(start,start+12).map(card));
  get("morePlaces").hidden=list.childElementCount>=matches.length;
 }
 function render(){
  const q=norm(input.value);
  const scores=new Map();
  for(const id of ids){
   if(region.value&&area(id)!==region.value)continue;
   const score=q?Math.min(...aliases.get(id).map(s=>s===q?0:s.startsWith(q)?1:s.includes(q)?2:3)):0;
   if(score<3)scores.set(id,score);
  }
  matches=[...scores.keys()].sort((a,b)=>scores.get(a)-scores.get(b));
  get("homeStatus").textContent=matches.length?"找到 "+matches.length+" 个国家和地区":"没有匹配项，请调整地区或关键词。";
  tiles.classed("dim",([id])=>!scores.has(id)).classed("hit",([id])=>!!q&&scores.get(id)===0);
  list.replaceChildren();more();
 }
 input.oninput=region.onchange=render;
 input.onkeydown=e=>{if(e.key==="Enter"&&!e.isComposing&&matches.length===1)location.href=href(matches[0])};
 get("morePlaces").onclick=more;
 render();
}
