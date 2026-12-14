"use strict";
mount("compare");
let selected,key,yearIntent,compareRows,fromLatest;
$("compareMetric").innerHTML=strengthOptions();
$("reset").textContent="重置全部条件";
$("barNote").insertAdjacentHTML("afterend",'<button id="compareRecent" hidden></button>');
function restoreComparison(p=new URLSearchParams(location.search)){
 selected=[...new Set((p.get("ids")||"JPN,USA,KOR").toUpperCase().split(",").filter(id=>known(ent,id)))].slice(0,8);
 if(!selected.length)selected=["JPN","USA","KOR"];
 key=known(strength.metrics,p.get("m"))?p.get("m"):"SP.POP.TOTL";
 const y=p.get("y");
 // An explicit y= records the user's empty selection across reloads.
 yearIntent=y===""||/^\d{4}$/.test(y)?y:String(commonStrengthYear(selected,key)??"");
 fromLatest=y==="latest"||p.get("from")==="latest";
 render();
}
function render(){
 $("chosen").innerHTML=selected.map(id=>`<button data-id="${id}" ${selected.length===1?'disabled':''}>${esc(ent[id][0])} ×</button>`).join('');
 $("chosen").querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>{selected=selected.filter(x=>x!==b.dataset.id);fromLatest=false;render()});
 $("selectionNote").textContent=`已选 ${selected.length} / 8 个`;
 const y=yearIntent,m=strength.metrics[key],common=commonStrengthYear(selected,key);
 const options=m.years.slice().reverse().map(v=>[v,v]);
 if(y&&!m.years.includes(+y))options.unshift([y,`${y} 年（无观测）`]);
 $("year").innerHTML=opt([["","请选择年份"],...options],y);
 $("compareMetric").value=key;
 compareRows=selected.map(id=>({id,p:y?strengthPoint(id,key,y):null}));
 const missing=compareRows.filter(r=>!r.p).length;
 const notes=[];
 if(fromLatest)notes.push("最新可得数据可能混年，比较仅使用同年数据。"+(common?"已采用所选对象的最近共同年份。":""));
 if(!y)notes.push("请选择年份。");
 else{
  notes.push(`${y} 年 · ${m.unit}。指定年份缺值不从其他年份补填。`);
  if(missing===selected.length)notes.push("当前年份无可用观测。");
  if(missing)notes.push(`${missing} 个国家或地区暂无数据。`);
 }
 if(!common)notes.push("所选国家或地区没有共同可比年份，请调整对象、指标或手动选择年份。");
 $("barNote").textContent=notes.join("");
 $("compareRecent").hidden=!common||String(common)===y;
 $("compareRecent").textContent=common?`改用最近共同年份（${common} 年）`:"";
 $("compareRecent").onclick=()=>chooseYear(String(common));
 const context={m:key,...(y?{y}:{})};
 const profile=id=>route("profile",{id,...context});
 $("strengthCompareResult").innerHTML='<table><thead><tr><th>国家或地区</th><th>数值</th><th>单位</th><th>年份</th><th>状态与脚注</th></tr></thead><tbody>'+compareRows.map(({id,p})=>`<tr><td><a href="${esc(profile(id))}">${esc(ent[id][0])}</a></td><td>${p?`<button class="link" data-id="${id}">${fmt(p.value,10)}</button>`:y?'暂无数据':'请选择年份'}</td><td>${esc(m.unit)}</td><td>${y||'—'}</td><td>${esc(p?.flag)||'—'}</td></tr>`).join('')+'</tbody></table>';
 $("strengthCompareResult").querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>proof(key,b.dataset.id,+y));
 const ids=selected.join(","),url=route("compare",{ids,m:key,y,...(fromLatest?{from:"latest"}:{})});
 $("mainNav").querySelector('[href^="compare.html"]').href=url;
 $("mainNav").querySelector('[href^="rankings.html"]').href=route("rankings",{...context,focus:selected[0],ids});
 $("mainNav").querySelector('[href^="profile.html"]').href=profile(selected[0]);
 if(new URL(url,location.href).search!==location.search)history.replaceState(history.state,"",url+location.hash);
}
function chooseYear(y){yearIntent=y;fromLatest=false;render()}
function chooseMetric(k){key=k;fromLatest=false;render()}
suggest('compareSearch',id=>{if(selected.length<8&&!selected.includes(id)){selected.push(id);fromLatest=false;render()}},{label:'添加比较国家或地区'});
$("compareMetric").onchange=()=>chooseMetric($("compareMetric").value);
$("year").onchange=()=>chooseYear($("year").value);
$("changeMetric").onclick=()=>{
 strengthPicker(key,chooseMetric);
 const rankings=document.querySelector('dialog a[href^="rankings.html"]');
 if(rankings)rankings.href=$("mainNav").querySelector('[href^="rankings.html"]').href;
};
$("definition").onclick=()=>proof(key);
$("exportCompare").onclick=()=>saveCsv('comparison.csv',['代码','国家','数值','单位','年份','状态与脚注','来源'],compareRows.map(({id,p})=>[id,ent[id][0],p?.value,strength.metrics[key].unit,yearIntent,p?.flag,metrics[key].url]));
$("reset").onclick=()=>{$("compareSearchInput").value="";restoreComparison(new URLSearchParams())};
restoreComparison();
for(const event of ["pageshow","popstate"])window.addEventListener(event,()=>setTimeout(()=>restoreComparison(),0));
