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
// The signed data index remains intact. Derive the reader-facing sample
// from its exact year selection, without backfilling an earlier observation.
const rankCache=new WeakMap();
function isLocalEstimate(flag){
 return /statistical_model_estimate|自建|面板趋势模型/i.test(flag||"");
}
function eligibleRanks(key,mode="latest"){
 const rows=STRENGTH_DATA.metrics[key]?.rankings[mode];
 if(!rows)return [];
 if(!rankCache.has(rows)){
  const visible=rows.filter(row=>!isLocalEstimate(row.flag));
  let rank=0;
  rankCache.set(rows,visible.map((row,i)=>{
   if(i===0||visible[i-1].value!==row.value)rank=i+1;
   return {...row,rank};
  }));
 }
 return rankCache.get(rows);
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
// On pages with a single active series, reject broken deep links before drawing or rewriting them.
function rejectUnknownSelection(page){
 if(invalidRequestedEntity)return true;
 const requested=params.get("m"),year=params.get("y");
 const metricError=params.getAll("m").length>1||requested!==null&&!known(metrics,requested);
 const yearError=params.getAll("y").length>1||year!==null&&year!=="latest"&&!years.some(y=>String(y)===year);
 if(!metricError&&!yearError)return false;
 const message=[metricError?"指标「"+requested+"」":"",yearError?"年份「"+year+"」":""].filter(Boolean).join("、");
 const link=route(page,{id:currentCode,...(!metricError&&requested?{m:requested}:{}),...(!yearError&&year?{y:year}:{})});
 document.title="查询条件不可用 · 经纬志";
 $("main").innerHTML=`<section id="selectionError" role="alert"><h1>查询条件不可用</h1><p>${esc(message)}未收录或出现多次，未代入其他数据。</p><a href="${esc(link)}">移除无效条件，查看${esc(ent[currentCode][0])} →</a></section>`;
 return true;
}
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
// Keep editorial notes distinct from source flags and comparison eligibility.
const powerKeys=["EG.ELC.ACCS.ZS","EG.ELC.ACCS.UR.ZS","EG.ELC.ACCS.RU.ZS"];
function comparisonMetric(k){
 return typeof STRENGTH_DATA!=="undefined"&&known(STRENGTH_DATA.metrics,k)?STRENGTH_DATA.metrics[k]:null;
}
// Compare the separately reported share with a diagnostic based on published headcounts.
// Never use a derived ratio to fill gaps or silently replace a source observation.
function urbanRatioNote(id,y){
 const data=obs[id],city=data?.["SP.URB.TOTL"],total=data?.["SP.POP.TOTL"],share=data?.["SP.URB.TOTL.IN.ZS"];
 const previous=Number(y)-1;
 if(![city,total,share].every(series=>Number.isFinite(series?.[y])&&Number.isFinite(series?.[previous]))||
    total[y]<=0||total[previous]<=0)return "";
 const reported=share[y]-share[previous],derived=100*(city[y]/total[y]-city[previous]/total[previous]);
 if(Math.sign(reported)===Math.sign(derived))return "";
 return `${previous}–${y} 年原表城市人口占比变化为 ${signed(reported,"",7)} 个百分点，用两年公布的城市人口分别除以总人口后相减为 ${signed(derived,"",7)} 个百分点。变化方向不同，可能受公布精度或统计口径影响。保留原表占比。`;
}
function reviewNote(id,k,y){
 if(!id||!y)return "";
 const missing=comparisonMetric(k)?.missingNotes?.[id]?.[y];
 if(missing)return missing.reading;
 if(k==="SP.URB.TOTL"||k==="SP.URB.GROW")return urbanRatioNote(id,y);
 if(!powerKeys.includes(k))return "";
 const values=powerKeys.map(code=>obs[id]?.[code]?.[y]);
 if(!values.every(Number.isFinite))return "";
 const [total,urban,rural]=values;
 if(total>=Math.min(urban,rural)&&total<=Math.max(urban,rural))return "";
 return `${y} 年全国 ${fmt(total,4)}%，城市 ${fmt(urban,4)}%，农村 ${fmt(rural,4)}%。全国值不在城乡两值之间。请核对覆盖范围、时点、估算方法与舍入精度，原值保留。`;
}
function reviewHtml(id,k,y){
 const note=reviewNote(id,k,y);
 return note?`<small class="data-caution"><b>核查提示</b>　${esc(note)}</small>`:"";
}
function proof(k,id,y){
 const m=metrics[k],e=id&&ent[id],v=obs[id]?.[k]?.[y],comparison=comparisonMetric(k);
 const flag=flags[id]?.[k]?.[y]||comparison?.missingNotes?.[id]?.[y]?.note;
 const reason=comparison&&id&&y&&typeof strengthExclusion==="function"?strengthExclusion(id,k,y):"";
 const uis=m.source==="UNESCO UIS";
 const wdi=m.source==="WDI",url=wdi?"https://data.worldbank.org/indicator/"+k:m.url;
 let point=e&&y?`<article><div class="eyebrow">${esc(e[0])}　·　${y}</div><h2>${v==null?"本年未收录":fmt(v,10)+" "+esc(m.unit)}</h2>${reason?`<p class="data-caution">以上为原始观测。${esc(reason)}，不计入排名、比较或有效样本。</p>`:""}${reviewHtml(id,k,y)}${flag?`<p class="note">原表标记　${esc(flag)}</p>`:""}</article>`:"";
 return overlay(m.label,`${point}<article>${comparison?.reading?`<p>${esc(comparison.reading)}</p>`:""}<p><b>${esc(m.en)}</b></p><p>${esc(m.source)}　·　${esc(k)}　·　${esc(m.release)}</p><p class="note">${esc(m.description)}</p></article><article><p>${esc(m.provider)}</p><p>${link(url,wdi?"世界银行指标页":uis?"UIS 数据及元数据":"发布机构数据")}　${m.doc?link(m.doc,uis?"UIS 使用条款":"元数据")+"　":""}${link(m.terms_url,m.terms)}</p><details><summary>原始文件与 SHA-256</summary><p>${link(m.url,wdi?"WDI 整库 ZIP（约 282 MB）":"原始数据")}　${esc(m.file)}</p><code>${esc(m.sha)}</code></details></article>`)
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

