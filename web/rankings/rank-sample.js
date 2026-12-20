"use strict";
// Filter the published country list, never the broader map entity catalogue.
function rankSample(key,mode,focus,regional){
 const labels={
  "South Asia":"南亚","East Asia & Pacific":"东亚与太平洋",
  "Middle East, North Africa, Afghanistan & Pakistan":"中东、北非、阿富汗与巴基斯坦",
  "Latin America & Caribbean":"拉丁美洲与加勒比","North America":"北美",
  "Sub-Saharan Africa":"撒哈拉以南非洲","Europe & Central Asia":"欧洲与中亚"
 };
 const region=id=>geo[id]?.[1]?.trim();
 const area=region(focus);
 const local=!!(regional&&area);
 const countries=local?strength.countries.filter(id=>region(id)===area):strength.countries;
 const ordered=eligibleRanks(key,mode);
 let rank=0;
 const rows=local?ordered.filter(r=>countries.includes(r.id)).map((r,i,list)=>{
  if(!i||r.value!==list[i-1].value)rank=i+1;
  return {...r,rank};
 }):ordered;
 const index=rows.findIndex(r=>r.id===focus);
 const start=Math.max(0,Math.min(index-2,rows.length-5));
 return {area:labels[area]||area,local,label:local?(labels[area]||area):"世界",countries,rows,neighbors:rows.slice(start,start+5),current:rows[index]};
}
function rankScopeOptions(sample){
 return opt([["world","世界"],...(sample.area?[["region","所在地区 · "+sample.area]]:[])],sample.local?"region":"world");
}
function rankPair(left,right,key,mode){
 const pair=left+","+right;
 return route("compare",{pair,ids:pair,m:key,...(mode==="latest"?{}:{y:mode})});
}
