"use strict";
// All selectors use codes as keys. Place names are for search and display.
const {ent,metrics,obs,flags,geo,totals}=WORLD_DATA;
if(typeof STRENGTH_DATA!=="undefined")for(const {values,...meta} of STRENGTH_DATA.extra){
 metrics[meta.id]=meta;
 for(const [id,y,value,note] of values){
  ((obs[id]??={})[meta.id]??={})[y]=value;
  ((flags[id]??={})[meta.id]??={})[y]=note;
 }
}
const known=(data,id)=>Object.prototype.hasOwnProperty.call(data,id);
const requestedEntity=params.get("id"),normalizedEntity=requestedEntity?.toUpperCase();
const invalidRequestedEntity=requestedEntity!==null&&!known(ent,normalizedEntity);
const currentCode=known(ent,normalizedEntity)?normalizedEntity:"JPN";
if(requestedEntity!==null&&!invalidRequestedEntity&&requestedEntity!==normalizedEntity){
 const url=new URL(location.href);url.searchParams.set("id",normalizedEntity);history.replaceState(null,"",url);
}
if(invalidRequestedEntity){
 document.body.classList.add("invalid-entity");
 const style=document.createElement("style");style.textContent=".invalid-entity .hero,.invalid-entity main>*{display:none}.invalid-entity main>#entityError{display:block}";document.head.append(style);
 document.addEventListener("DOMContentLoaded",()=>{
  document.title="未收录的条目 · 经纬志";
  const main=$("main");if(main){main.innerHTML=`<section id="entityError"><h1>未收录的条目</h1><p>请求的代码 ${esc(requestedEntity)} 不在当前收录范围，未使用其他国家的数据代替。</p><div id="entitySearch"></div><a href="profile.html">浏览国家档案</a></section>`;suggest("entitySearch",id=>location.href=route("profile",{id}));}
 });
}
const currentMetric=known(metrics,params.get("m"))?params.get("m"):"SP.POP.TOTL";
years.splice(0,years.length,...[...new Set(Object.values(obs).flatMap(a=>Object.values(a).flatMap(b=>Object.keys(b).map(Number))))].sort((a,b)=>a-b));
const currentYear=years.includes(+params.get("y"))?+params.get("y"):years.at(-1);
const collator=new Intl.Collator("zh-Hans-CN");
const byName=(i,j)=>collator.compare(ent[i][0],ent[j][0])||i.localeCompare(j);
const ids=Object.keys(ent).sort(byName),focusIds=Object.keys(PROFILES);
const favorites=[...new Set([...focusIds,...ids])],lookups={};
for(const k of ids)lookups[k]=[k,...ent[k].slice(0,3)].map(norm);
for(const [k,s] of atlasAliases)lookups[k].push(norm(s));
function matches(q,list=favorites){
 q=norm(q);if(!q)return list;
 return list.map(k=>[k,Math.min(...lookups[k].map(a=>a===q?0:a.startsWith(q)?1:a.includes(q)?2:3))]).filter(v=>v[1]<3).sort((a,b)=>a[1]-b[1]).map(v=>v[0])
}
function suggest(node,select,options={}){
 const host=typeof node==="string"?$(node):node,results=host.id+"Options",label=options.label||"搜索国家和地区";
 host.classList.add("suggest");
 host.innerHTML=`<div class="seek"><svg aria-hidden="true" viewBox="0 0 24 24" height="20" width="20" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10" cy="10" r="6.8"/><path d="m15 15 6 6"/></svg><input type="search" id="${host.id}Input" placeholder="${esc(label)}" aria-label="${esc(label)}" spellcheck="false" autocomplete="off" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-controls="${results}"></div><div class="results" role="listbox" aria-label="检索结果" id="${results}" hidden></div>`;
 const input=host.querySelector("input"),box=$(results);
 let list=[],pointer=0;
 function hide(){box.hidden=true;input.setAttribute("aria-expanded","false");input.removeAttribute("aria-activedescendant")}
 function mark(){Array.from(box.children).forEach((n,i)=>{if(n.getAttribute("role")==="option")n.setAttribute("aria-selected",pointer===i)});const sel=box.querySelectorAll('[role="option"]')[pointer];if(sel){input.setAttribute("aria-activedescendant",sel.id);sel.scrollIntoView({block:"nearest"})}else input.removeAttribute("aria-activedescendant")}
 function show(){
  list=matches(input.value,options.list?.()||favorites);pointer=0;
  box.innerHTML=list.map((id,i)=>`<div role="option" id="${results}-${i}" data-idx="${i}"><b>${esc(ent[id][0])}</b><small>${esc(ent[id][1])}</small><span>${id}</span></div>`).join("")||'<span class="note" role="status">没有匹配项，试试英文名或三位代码。</span>';
  box.hidden=false;input.setAttribute("aria-expanded","true");mark()
 }
 function pick(index=pointer){if(!list[index])return;input.value="";hide();input.blur();select(list[index])}
 box.addEventListener("pointerdown",e=>{if(e.pointerType==="mouse")e.preventDefault()});
 box.onclick=e=>{let t=e.target.closest("[data-idx]");if(t)pick(+t.dataset.idx)};
 input.oninput=show;input.onfocus=show;input.onclick=()=>{if(box.hidden)show()};
 document.addEventListener("pointerdown",e=>{if(!host.contains(e.target))hide()});
 input.onkeydown=e=>{
  if(e.key==="Escape"){e.preventDefault();hide();return}
  if(e.key==="Tab"){hide();return}
  if(e.isComposing)return;
  if(e.key==="Enter"){e.preventDefault();if(box.hidden)show();pick()}
  if(e.key==="ArrowDown"||e.key==="ArrowUp"){e.preventDefault();if(box.hidden){show();return}pointer=Math.max(0,Math.min(pointer+(e.key==="ArrowDown"?1:-1),list.length-1));mark()}
 };
 return input
}
function compact(v,d=2){
 if(!Number.isFinite(v))return "—";
 const abs=Math.abs(v);if(abs===0)return "0";
 if(abs<.001)return v.toExponential(2);
 for(const [div,unit] of [[1e12,"万亿"],[1e8,"亿"],[1e4,"万"]])if(abs>=div)return fmt(v/div,d)+unit;
 return fmt(v,abs<1?4:d)
}
function latestValue(id,k){
 const v=obs[id]?.[k]||{},y=Object.keys(v).at(-1);return [y?+y:null,v[y]]
}
function deltaText(a,b,unit,compactOnly=false){
 if(!Number.isFinite(a)||!Number.isFinite(b))return "端点缺测";
 if(unit==="%")return signed(b-a," 个百分点");
 if(a>0&&b>=0)return signed(diff(b,a),"%");
 return (b-a>0?"+":"")+compact(b-a)+(compactOnly?"":" "+unit)
}
function proof(k,id,y){
 const m=metrics[k],e=id&&ent[id],v=obs[id]?.[k]?.[y],flag=flags[id]?.[k]?.[y];
 const wdi=m.source==="WDI",url=wdi?"https://data.worldbank.org/indicator/"+k:m.url;
 let point=e?`<article><div class="eyebrow">${esc(e[0])}　·　${y}</div><h2>${v==null?"本年未收录":fmt(v,10)+" "+esc(m.unit)}</h2>${flag?`<p class="note">原表标记　${esc(flag)}</p>`:""}</article>`:"";
 return overlay(m.label,`${point}<article><p><b>${esc(m.en)}</b></p><p>${esc(m.source)}　·　${esc(k)}　·　${esc(m.release)}</p><p class="note">${esc(m.description)}</p></article><article><p>${esc(m.provider)}</p><p>${link(url,wdi?"世界银行指标页":"发布机构数据")}　${m.doc?link(m.doc,"元数据")+"　":""}${link(m.terms_url,m.terms)}</p><details><summary>原始文件与 SHA-256</summary><p>${link(m.url,wdi?"WDI 整库 ZIP（约 282 MB）":"原始数据")}　${esc(m.file)}</p><code>${esc(m.sha)}</code></details></article>`)
}
function metricOptions(selected,filter="",source=""){
 let keys=Object.keys(metrics).filter(k=>{const m=metrics[k];return (!source||source===m.source)&&norm([m.label,m.en,m.unit,m.source,k,domains[m.domain-1]].join(" ")).includes(norm(filter))});
 return domains.map((s,i)=>{
  let items=keys.filter(k=>metrics[k].domain===i+1).map(k=>[k,metrics[k].label+"　"+metrics[k].unit]);
  return items.length?`<optgroup label="${numberTag(i+1)}　${esc(s)}">${opt(items,selected)}</optgroup>`:""
 }).join("")
}
function pickMetric(selected,callback){
 const d=overlay("选择跨国指标",`<div class="controls"><input id="metricQuery" class="grow" type="search" aria-label="搜索指标" placeholder="输入领域、指标、单位或代码"><select id="providerPick" aria-label="数据口径">${opt([["","全部来源"],...[...new Set(Object.values(metrics).map(m=>m.source))].map(s=>[s,s])],"")}</select></div><div id="metricResults" class="metric-list"></div>`);
 function render(){
  const q=norm($("metricQuery").value),s=$("providerPick").value;
  $("metricResults").innerHTML=domains.map((name,i)=>{
   const relevant=Object.values(metrics).filter(m=>m.domain===i+1&&(!s||s===m.source)&&norm([name,m.label,m.en,m.unit,m.source,m.id].join(" ")).includes(q));
   return relevant.length?`<h3>${numberTag(i+1)}　${esc(name)}</h3>`+relevant.map(m=>`<button data-metric="${m.id}" aria-pressed="${selected===m.id}"><span>${esc(m.label)}　·　${esc(m.unit)}</span><small>${esc(m.source)}　${m.entities} 个地区</small></button>`).join(""):""
  }).join("")||'<p class="empty">没有匹配指标</p>'
 }
 render();$("metricResults").onclick=e=>{const b=e.target.closest("button");if(b){d.close();callback(b.dataset.metric)}};
 $("metricQuery").oninput=debounce(render,60);$("providerPick").onchange=render;$("metricQuery").focus()
}
function licenseNotice(i){
 return ({
 GRC:'来源包括 Hellenic Statistical Authority（ELSTAT）。资料已经翻译和汇总，ELSTAT 对本项目的加工与解读不承担责任。',
 BGD:'来源包括 Bangladesh Bureau of Statistics（BBS），Statistical Pocketbook Bangladesh 2025。仅摘录署名统计事实，原始出版物的商业复制受限。',
 DNK:'包含 Danmarks Statistik 全国统计表的节选，按 CC BY 4.0 署名并整理为中文时间序列。',
 AUT:'Quelle: STATISTIK AUSTRIA。按原表选摘、翻译和计算，各表版本及其他来源见下方。',
 BEL:'含 Statbel（CC BY 4.0）与 Infrabel（CC0）数据，经节选和汇总。具体口径及版本见各表。',
 SGP:'包含新加坡政府开放数据，来源为 '+link("https://data.gov.sg/","data.gov.sg")+'，依据 '+link("https://data.gov.sg/open-data-licence","Singapore Open Data Licence")+' 使用。',
 NZL:'This work is based on Stats NZ’s data which are licensed by Stats NZ for re-use under the '+link("https://creativecommons.org/licenses/by/4.0/","Creative Commons Attribution 4.0 International licence")+'.',
 AUS:'© Commonwealth of Australia · ABS。数据摘编与计算见各表，第三方材料按原声明使用。',
 CAN:'Adapted from Statistics Canada. 各表编号、版本及完整署名见该专题来源。'+link("https://www.statcan.gc.ca/en/terms-conditions/open-licence","Statistics Canada Open Licence"),
 GBR:'Contains public sector information licensed under the '+link("https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/","Open Government Licence v3.0")+'.',
 MYS:'来源包括 Department of Statistics Malaysia、Ministry of Transport Malaysia 及 data.gov.my，逐项署名和 CC BY 条件见专题。',
 ARE:'道路事故资料摘自阿联酋内政部 Bayanat，并据 '+link("https://carinsurance.ae/research/uae-traffic-statistics/","Carinsurance.ae 公开汇编")+' 筛选、译注。原开放数据按 '+link("https://creativecommons.org/licenses/by/4.0/","CC BY 4.0")+' 署名。',
 NOR:'Statistics Norway（SSB）表中数据经筛选和计算。'+link("https://creativecommons.org/licenses/by/4.0/","CC BY 4.0"),
 FIN:'Source: Statistics Finland. 数据经筛选和重排。'+link("https://creativecommons.org/licenses/by/4.0/","CC BY 4.0"),
 ESP:'来源包括 INE（CC BY 4.0，第三方内容除外）、IGAE、DGT，© AEMET / Fuente: AEMET。'
 })[i]||""
}

