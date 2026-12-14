"use strict";
// The same viewer accepts a national source snapshot and the Japanese multi-version series.
function study(target,db){
 const years=[2021,2022,2023,2024,2025];
 const input=typeof target==="string"?$(target):target;
 const lookup=Object.fromEntries(db.sources.map(s=>[s.id,s]));
 const metrics=db.series,highlight=new Map();
 const nav=number=>{let d=Number(number);return d>=1&&d<=15&&Number.isInteger(d)?d:0};
 let active=nav(params.get("domain"))||db.initial||1;
 if(db.highlight){const index=metrics.findIndex(m=>m.source===db.highlight);if(index>=0){active=metrics[index].domain;highlight.set(active,index)}}
 let fiveOnly=false,q="",view=[];
 function evidence(i,y){
  const m=metrics[i],r=m.refs?.[y]||{};return {source:r.source||m.source,locator:r.locator||m.locator,kind:r.kind||m.kind,period:r.period||m.period}
 }
 function inspect(i,y){
  const m=metrics[i],list=Object.entries(m.values).filter(([k])=>!y||k===y).reverse();
  overlay(m.name,`<p>${esc(m.period)}　·　${esc(m.unit)}　·　${esc(m.note||"")}</p>`+list.map(([year,v])=>{
   const e=evidence(i,year),s=lookup[e.source];
   return `<article><h3>${year}　${fmt(v,8)} ${esc(m.unit)}</h3><p><span class="pill">${esc(e.kind)}</span>　${esc(e.period)}　·　${esc(e.locator)}</p>${m.flags?.[year]?`<p class="note">原表附注　${esc(m.flags[year])}</p>`:""}${sourceItem(s)}${s?.sha256?`<details><summary>原始文件 SHA-256</summary><code>${esc(s.sha256)}</code></details>`:""}${(m.versions?.[year]||[]).map(t=>`<div class="note">对照版　${fmt(t.value,8)}　${esc(t.locator)}　${link(lookup[t.source].url,lookup[t.source].title)}</div>`).join("")}</article>`
  }).join(""))
 }
 input.innerHTML=`<div class="study-bar"><input type="search" id="seriesQuery" placeholder="搜索指标、单位或领域" aria-label="搜索专题指标"><label><input type="checkbox" id="fiveFilter">仅完整五年</label><button id="studyExport">导出所选 CSV ↓</button></div><div class="study"><nav class="subjects" id="subjects" aria-label="领域选择"></nav><div class="study-main"><div id="summ" class="note" role="status"></div><div id="findings"></div></div></div>`;
 const hasFive=m=>years.every(y=>Number.isFinite(m.values[y]));
 function makePlot(i){
  const m=metrics[i],include26=Number.isFinite(m.values[2026]),yy=include26?[...years,2026]:years;
  const dates=Object.keys(m.values).sort(),windowDates=dates.filter(y=>+y<=2025),start=dates[0],end=windowDates.at(-1)||dates.at(-1);
  if(!dates.length)return "";
  const delta=m.values[end]-m.values[start],percent=/[%％]/.test(m.unit);
  const single=dates.length===1||start===end||evidence(i,start).period!==evidence(i,end).period;
  const desc=single?(dates.length===1?"仅有一个观测期":"不同观测期请查原表"):`${start}–${end}　${percent?signed(delta," 个百分点"):m.values[start]>0&&m.values[end]>=0?signed(diff(m.values[end],m.values[start]),"%"):signed(delta," "+m.unit)}`;
  return `<div class="caption tight"><small>${esc(m.unit)} · ${esc(m.period)}</small><small>${esc(desc)}</small></div>${chart(yy.map(y=>[y,m.values[y]]),{unit:m.unit,desc:m.name,bar:single||Object.values(m.values).some(v=>v<0),precision:m.values[end]>10000?0:2,width:innerWidth<540?400:Math.max(470,yy.length*105),height:201})}<figcaption>${esc(m.note||evidence(i,end).kind||"")}　<button class="link" data-proof="${i}">查逐年来源与版本 ↗</button></figcaption>`
 }
 function render(){
  const eligible=metrics.map((m,i)=>i).filter(i=>{
   const m=metrics[i];return (!fiveOnly||hasFive(m))&&norm([domains[m.domain-1],m.name,m.unit,m.period,m.note||""].join(" ")).includes(norm(q))
  });
  view=eligible.filter(i=>!active||metrics[i].domain===active);
  $("subjects").innerHTML=["全部领域",...domains].map((name,d)=>`<button data-topic="${d}" aria-pressed="${active===d}"><span>${d?numberTag(d):"∑"}</span>${esc(name)}<span>${eligible.filter(i=>!d||metrics[i].domain===d).length}</span></button>`).join("");
  $("summ").textContent=`显示 ${view.length} / ${metrics.length} 项　·　点击表中的指标名切换图表，点击数值查看证据`;
  $("summ").style.marginBottom="10px";
  $("studyExport").disabled=!view.length;
  $("findings").innerHTML=db.sections.filter(s=>!active||s.domain===active).map(s=>{
   const d=s.domain,ids=view.filter(i=>metrics[i].domain===d);
   if(!ids.length&&(q||fiveOnly))return "";
   const i=ids.includes(highlight.get(d))?highlight.get(d):ids.find(i=>metrics[i].name===s.primary)??ids.find(i=>hasFive(metrics[i]))??ids[0];
   const yy=ids.some(i=>Number.isFinite(metrics[i].values[2026]))?[...years,2026]:years;
   const sources=(s.sources||[]).map(k=>lookup[k]).filter(Boolean);
   const table=ids.length?`<div class="table freeze" tabindex="0" role="region" aria-label="${esc(domains[d-1])}年度观测"><table><thead><tr><th scope="col">指标 / 单位与周期</th>${yy.map(y=>`<th scope="col">${y}</th>`).join("")}</tr></thead><tbody>${ids.map(j=>{
    let m=metrics[j];return `<tr data-row="${j}" class="${i===j?'focus':''}"><th scope="row"><button data-trace="${j}" data-domain="${d}">${esc(m.name)}</button><br><span class="note">${esc(m.unit)} · ${esc(m.period)}</span></th>${yy.map(y=>{let v=m.values[y];return `<td>${Number.isFinite(v)?`<button class="link" data-proof="${j}" data-year="${y}" aria-label="${esc(m.name)} ${y} ${fmt(v,6)} 查来源">${fmt(v,5)}${m.versions?.[y]?.length?"<sup>＊</sup>":m.flags?.[y]?"<sup>注</sup>":""}</button>`:"—"}</td>`}).join("")}</tr>`
   }).join("")}</tbody></table></div>`:'<p class="note">本节有文字研究和出处，暂无单列数值序列。</p>';
   return `<section id="d${d}" class="card"><div class="story"><div><div class="eyebrow">${esc(db.title)}　/　${numberTag(d)}</div><h2>${esc(domains[d-1])}</h2><p>${esc(s.text)}</p><p class="note">${esc(s.limit)}</p>${s.more?`<p>${s.more}</p>`:""}</div>${ids.length?`<figure><select aria-label="${esc(domains[d-1])}趋势指标" data-plot="${d}" id="plotMenu${d}">${opt(ids.map(j=>[j,metrics[j].name]),i)}</select><div id="plot${d}">${makePlot(i)}</div></figure>`:""}</div>${table}${sources.length?`<details><summary>本节参考资料 · ${sources.length} 份</summary>${sources.map(sourceItem).join("")}</details>`:""}</section>`
  }).join("")||'<p class="empty">没有相符的指标。清除关键词或取消完整五年筛选后重试。</p>'
 }
 function choose(d,j){
  highlight.set(d,j);$("plotMenu"+d).value=j;$("plot"+d).innerHTML=makePlot(j);
  all("[data-row]",$("d"+d)).forEach(t=>t.classList.toggle("focus",Number(t.dataset.row)===j))
 }
 $("subjects").onclick=e=>{
  let b=e.target.closest("button[data-topic]");if(!b)return;const offset=$("subjects").scrollLeft;
  active=Number(b.dataset.topic);render();$("subjects").scrollLeft=offset;
  $("subjects").querySelector('[aria-pressed=true]')?.focus({preventScroll:true})
 };
 $("findings").onclick=e=>{
  const b=e.target.closest("button");if(!b)return;
  if(b.dataset.proof!=null)inspect(Number(b.dataset.proof),b.dataset.year);
  if(b.dataset.trace!=null){choose(+b.dataset.domain,+b.dataset.trace);const el=$("plotMenu"+b.dataset.domain);if(el.getBoundingClientRect().top<0)el.scrollIntoView({block:"center"})}
 };
 $("findings").onchange=e=>{if(e.target.dataset.plot)choose(+e.target.dataset.plot,+e.target.value)};
 $("seriesQuery").oninput=debounce(e=>{q=e.target.value.trim();active=0;render()});
 $("fiveFilter").onchange=e=>{fiveOnly=e.target.checked;render()};
 $("studyExport").onclick=()=>saveCsv(db.id+"-selection.csv",["国别","领域","指标","单位","周期","年","数值","状态","机构","表名","定位","网址","备注","原表标记","来源校验 SHA-256"],view.flatMap(i=>Object.entries(metrics[i].values).map(([y,v])=>{let m=metrics[i],r=evidence(i,y),s=lookup[r.source];return [db.id,domains[m.domain-1],m.name,m.unit,r.period,y,v,r.kind,s.org,s.title,r.locator,s.url,m.note,m.flags?.[y],s.sha256]})));
 render();
 if(innerWidth<=860){const nav=$("subjects"),b=nav.querySelector('[aria-pressed=true]');if(b)nav.scrollLeft=b.offsetLeft-nav.offsetLeft-10}
}

