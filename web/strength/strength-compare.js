"use strict";
mount("compare");
let selected,key,yearIntent,compareRows,fromLatest,selectedCount,entityCount;
const entityIds=Object.keys(ent);
$("compareMetric").innerHTML=strengthOptions();
$("reset").textContent="重置全部条件";
$("barNote").insertAdjacentHTML("afterend",'<button id="compareRecent" hidden></button>');
function restoreComparison(p=new URLSearchParams(location.search)){
 globalThis.restorePair?.(p);
 selected=[...new Set((p.get("ids")||p.get("pair")||"JPN,USA,KOR").toUpperCase().split(",").filter(id=>known(ent,id)))].slice(0,8);
 if(!selected.length)selected=["JPN","USA","KOR"];
 // A profile may link to a global indicator outside the comparison catalogue.
 key=p.get("m")??"SP.POP.TOTL";
 joint.restore(p);
 const y=p.get("y");
 // An explicit y= records the user's empty selection across reloads.
 yearIntent=y===""||/^\d{4}$/.test(y)?y:known(strength.metrics,key)?String(commonStrengthYear(selected,key)??""):null;
 fromLatest=y==="latest"||p.get("from")==="latest";
 render();
}
function showUnavailableMetric(){
 const inCatalog=known(metrics,key);
 const label=inCatalog?metrics[key].label:key||"空指标代码";
 compareRows=[];
 const choice=new Option("暂不支持比较 · "+label,key,false,true);
 choice.id="unavailableMetric";
 choice.disabled=true;
 $("compareMetric").prepend(choice);
 $("compareMetric").value=key;
 $("year").replaceChildren(new Option(yearIntent?yearIntent+" 年":"未指定年份",yearIntent??""));
 $("compareRecent").hidden=true;
 $("compareRecent").onclick=null;
 $("barNote").textContent=inCatalog
  ?`「${label}」（${key}）暂不支持国家比较。请返回国家档案查看原指标，或选择其他指标后再导出。`
  :`未识别指标「${label}」。请检查链接或选择其他指标。`;
 const results=$("strengthCompareResult");
 results.replaceChildren();
 const profileUrl=route("profile",{id:selected[0],...(inCatalog?{view:"global",m:key}:{}),...(yearIntent?{y:yearIntent}:{})});
 if(inCatalog){
  const link=document.createElement("a");
  link.href=profileUrl;
  link.textContent="在"+ent[selected[0]][0]+"档案中查看原指标";
  results.append(link);
 }
 updateComparisonLinks(profileUrl,"rankings.html");
}
function updateComparisonLinks(profileUrl,rankingsUrl){
 const url=route("compare",{ids:selected.join(","),m:key,...(yearIntent!==null?{y:yearIntent}:{}),...(fromLatest?{from:"latest"}:{}),...joint.params(),...globalThis.pairState?.()});
 $("mainNav").querySelector('[href^="compare.html"]').href=url;
 $("mainNav").querySelector('[href^="rankings.html"]').href=rankingsUrl;
 $("mainNav").querySelector('[href^="profile.html"]').href=profileUrl;
 const target=new URL(url+location.hash,location.href);
 $("compareLink").href=target.href;
 $("compareUrl").value=target.href;
 $("copyStatus").textContent=target.protocol==="file:"?"离线链接包含本机路径，请在原目录使用。":"可收藏此链接，重开相同对象、指标和年份。";
 if(target.search!==location.search){
  try{history.replaceState(history.state,"",target.href)}
  catch{ $("copyStatus").textContent+=" 地址栏未更新，请使用上方查询链接。" }
 }
 globalThis.renderPair?.();
}
$("copyCompare").onclick=async()=>{
 const field=$("compareUrl"),url=field.value;
 try{
  await navigator.clipboard.writeText(url);
  if(field.value===url)$("copyStatus").textContent="已复制查询链接。"+(location.protocol==="file:"?"请在本机原目录使用。":"");
 }catch{
  if(field.value!==url)return;
  field.focus();field.select();
  $("copyStatus").textContent="已选中查询链接，请手动复制。";
 }
};
function render(){
 $("chosen").innerHTML=selected.map(id=>`<button data-id="${id}" ${selected.length===1?'disabled':''}>${esc(ent[id][0])} ×</button>`).join('');
 $("chosen").querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>{selected=selected.filter(x=>x!==b.dataset.id);fromLatest=false;render()});
 $("selectionNote").textContent=`已选 ${selected.length} / 8 个`;
 $("unavailableMetric")?.remove();
 const supported=known(strength.metrics,key);
 for(const id of ["definition","exportCompare","year"])$(id).disabled=!supported;
 $("exportCompare").disabled=!supported||!yearIntent;
 joint.update(key,selected,yearIntent);
 globalThis.studyNotebook?.sync();
 if(!supported)return showUnavailableMetric();
 const y=yearIntent,m=strength.metrics[key],common=commonStrengthYear(selected,key);
 const options=m.years.slice().reverse().map(v=>[v,v]);
 if(y&&!m.years.includes(+y))options.unshift([y,`${y} 年（无观测）`]);
 $("year").innerHTML=opt([["","请选择年份"],...options],y);
 $("compareMetric").value=key;
 compareRows=selected.map(id=>strengthObservation(id,key,y));
 selectedCount=y?compareRows.filter(r=>r.p).length:null;
 entityCount=y?entityIds.filter(id=>strengthPoint(id,key,y)).length:null;
 const missing=compareRows.filter(r=>!r.p&&!r.reason).length;
 const excluded=compareRows.filter(r=>r.reason).length;
 const notes=[];
 if(fromLatest)notes.push("最新可得数据可能混年，比较仅使用同年数据。"+(common&&String(common)===y?"已采用所选对象的最近共同年份。":""));
 if(!y)notes.push("请选择年份。");
 else{
  notes.push(`${y} 年 · ${m.unit}。指定年份缺值不从其他年份补填。`);
  notes.push(`所选有效样本 ${selectedCount} / ${selected.length}，全体实体同年有效样本 ${entityCount} / ${entityIds.length}。零值计入有效样本。`);
  if(!entityCount)notes.push("当前年份无可用观测。");
  if(missing)notes.push(`${missing} 个国家或地区暂无数据。`);
  if(excluded)notes.push(`${excluded} 个按口径排除。`);
 }
 if(m.reading)notes.push(m.reading);
 if(!common)notes.push("所选国家或地区没有共同可比年份，请调整对象、指标或手动选择年份。");
 $("barNote").textContent=notes.join("");
 $("compareRecent").hidden=!common||String(common)===y;
 $("compareRecent").textContent=common?`改用最近共同年份（${common} 年）`:"";
 $("compareRecent").onclick=()=>chooseYear(String(common));
 const context={m:key,...(y?{y}:{})};
 const profile=id=>route("profile",{id,...context});
 $("strengthCompareResult").innerHTML='<table><thead><tr><th>国家或地区</th><th>数值</th><th>单位</th><th>年份</th><th>状态与脚注</th></tr></thead><tbody>'+compareRows.map(({id,p,status,reason,flag})=>{
  const value=p?`<button class="link" data-id="${id}">${fmt(p.value,10)}</button>`:reason||!y?"":"暂无数据";
  return `<tr><td><a href="${esc(profile(id))}">${esc(ent[id][0])}</a></td><td>${value}</td><td>${esc(m.unit)}</td><td>${y||'—'}</td><td>${esc([status,reason,flag].filter(Boolean).join(" · "))}${reviewHtml(id,key,y)}</td></tr>`;
 }).join('')+'</tbody></table>';
 $("strengthCompareResult").querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>proof(key,b.dataset.id,+y));
 updateComparisonLinks(profile(selected[0]),route("rankings",{...context,focus:selected[0],ids:selected.join(",")}));
}
function chooseYear(y){yearIntent=y;fromLatest=false;render()}
function chooseMetric(k){
 joint.swapPrimary(key,k);
 key=k;
 if(yearIntent===null)yearIntent=String(commonStrengthYear(selected,key)??"");
 fromLatest=false;
 render();
}
suggest('compareSearch',id=>{if(selected.length<8&&!selected.includes(id)){selected.push(id);fromLatest=false;render()}},{label:'添加比较国家或地区'});
$("compareMetric").onchange=()=>chooseMetric($("compareMetric").value);
$("year").onchange=()=>chooseYear($("year").value);
$("changeMetric").onclick=()=>{
 strengthPicker(key,chooseMetric);
 const rankings=document.querySelector('dialog a[href^="rankings.html"]');
 if(rankings)rankings.href=$("mainNav").querySelector('[href^="rankings.html"]').href;
};
$("definition").onclick=()=>proof(key);
$("exportCompare").onclick=()=>saveCsv('comparison.csv',
 ['代码','国家','数值','单位','年份','状态与脚注','来源','指标代码','指标','状态','排除原因','所选有效样本','所选实体数','全体有效样本','全体实体数','来源机构','许可','许可链接',...reviewColumn([key])],
 compareRows.map(({id,p,status,reason,flag})=>[id,ent[id][0],p?.value,strength.metrics[key].unit,yearIntent,flag,metrics[key].url,
  key,strength.metrics[key].label,status,reason,selectedCount,selected.length,entityCount,entityIds.length,
  metrics[key].provider,metrics[key].terms,metrics[key].terms_url,...reviewColumn([key],id,yearIntent)]));
$("reset").onclick=()=>{$("compareSearchInput").value="";globalThis.studyNotebook?.clear();restoreComparison(new URLSearchParams(globalThis.pairState?.().pair?"":"ids=JPN,USA,KOR"))};
restoreComparison();
$("main").removeAttribute("inert");
$("main").removeAttribute("aria-busy");
// Initial render has already normalized the URL. Re-reading it would erase validation notices.
window.addEventListener("pageshow",event=>{
 if(event.persisted)setTimeout(()=>restoreComparison(),0);
});
window.addEventListener("popstate",()=>setTimeout(()=>restoreComparison(),0));
