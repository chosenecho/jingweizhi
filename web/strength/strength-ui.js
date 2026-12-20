"use strict";
const strength=STRENGTH_DATA;
const urbanKeys=["SP.URB.TOTL","SP.URB.TOTL.IN.ZS","SP.URB.GROW","SP.POP.TOTL"];
const urbanReady=[...urbanKeys,...powerKeys].every(k=>known(strength.metrics,k)&&known(metrics,k));
const urbanGroups={all:"全部",downUp:"人数降、占比升",upDown:"人数升、占比降",other:"同向或持平",missing:"不可比"};
function urbanHref(id,year,group="all",cut){
 return route("urban",{id,y:year&&year!=="latest"?year:2024,...(group==="all"?{}:{group}),...(cut?{cut}:{})});
}
function validUrbanStudy(keys,year,group,cut){
 return urbanReady&&/^202[1-5]$/.test(year)&&typeof group==="string"&&known(urbanGroups,group)&&
  (cut===undefined||cut==="0.01")&&
  [urbanKeys,powerKeys].some(preset=>keys.length===preset.length&&preset.every(k=>keys.includes(k)));
}
function strengthExclusion(id,key,year){
 const m=strength.metrics[key];
 if(Object.hasOwn(m,"excluded"))return m.excluded[id]?.[year]||"";
 return /forecast|projection|budget|预测|预算|计划值/i.test(flags[id]?.[key]?.[year]||"")?"旧版脚注筛选规则命中预测、预算或计划值关键词":"";
}
function strengthPoint(id,key,mode="latest"){
 if(mode==="latest")return strength.metrics[key]?.latest[id];
 const v=obs[id]?.[key]?.[mode],flag=flags[id]?.[key]?.[mode]||"";
 return Number.isFinite(v)&&!strengthExclusion(id,key,mode)?{year:+mode,value:v,flag}:null
}
function strengthObservation(id,key,year){
 if(!year)return {id,status:"请选择年份"};
 const p=strengthPoint(id,key,year);
 if(p)return {id,p,status:p.value===0?"有值（零值）":"有值",flag:p.flag};
 if(Number.isFinite(obs[id]?.[key]?.[year])){
  return {id,status:"按口径排除",reason:strengthExclusion(id,key,year),flag:flags[id]?.[key]?.[year]};
 }
 const m=strength.metrics[key];
 return {id,status:m.years.includes(+year)?"缺测":"该年无值",flag:m.missingNotes?.[id]?.[year]?.note};
}
// Unrelated studies keep their existing export format.
function reviewColumn(keys,id,year,key){
 if(!keys.some(k=>k==="SP.URB.TOTL"||k==="SP.URB.GROW"||powerKeys.includes(k)||strength.metrics[k]?.missingNotes))return [];
 if(!id)return ["经纬志核查提示"];
 return [[...new Set((key?[key]:keys).map(k=>reviewNote(id,k,year)).filter(Boolean))].join("；")];
}
function strengthRanks(key,mode){
 return typeof eligibleRanks==="function"?eligibleRanks(key,mode):strength.metrics[key]?.rankings[mode]||[];
}
function strengthRank(id,key,mode="latest"){return strengthRanks(key,mode).find(r=>r.id===id)}
function strengthOptions(selected){return strength.domains.map((d,n)=>`<optgroup label="${esc(d)}">${opt(Object.entries(strength.metrics).filter(([k,m])=>m.domain===n).map(([k,m])=>[k,m.label]),selected)}</optgroup>`).join("")}
function strengthPicker(selected,callback){
 const d=overlay("选择关键指标",'<input id="strengthQuery" type="search" placeholder="搜索领域、指标或代码" aria-label="搜索关键指标"><div id="strengthResults" class="metric-list"></div><p><a href="rankings.html">指标、覆盖及排名 →</a></p>');
 const render=()=>{$("strengthResults").innerHTML=strength.domains.map((name,n)=>{const list=Object.entries(strength.metrics).filter(([k,m])=>m.domain===n&&norm(name+m.label+k).includes(norm($("strengthQuery").value)));return list.length?`<h3>${esc(name)}</h3>`+list.map(([k,m])=>`<button data-metric="${k}" aria-pressed="${selected===k}">${esc(m.label)} · ${esc(m.unit)}</button>`).join(""):""}).join("")||'<p>没有匹配的关键指标</p>'};
 render();$("strengthQuery").oninput=render;$("strengthResults").onclick=e=>{const b=e.target.closest("[data-metric]");if(b){d.close();callback(b.dataset.metric)}}
}
function strengthSeries(id,key){
 const ys=Object.keys(obs[id]?.[key]||{}).map(Number).sort((a,b)=>a-b);
 return ys.length?Array.from({length:ys.at(-1)-ys[0]+1},(_,i)=>ys[0]+i).map(y=>[y,strengthPoint(id,key,y)?.value??null]):[];
}
const domainPrimary=strength.domain_config.map(d=>d.primary);
function strengthMode(){return /^\d{4}$/.test(params.get('y')||'')?params.get('y'):'latest'}
function strengthRankingUrl(id,k){return route('rankings',{m:k,y:strengthMode(),focus:id})}
function estimateLabel(flag){
 if(/statistical_model_estimate|自建|面板趋势模型/i.test(flag||""))return "（自建模型估算）";
 if(/模型|估算|estimate|modelled/i.test(flag||""))return "（估算）";
 if(/暂定|provisional/i.test(flag||""))return "（暂定）";
 return "";
}
function strengthDisplay(value){
 for(const [scale,label] of [[1e12,"万亿"],[1e8,"亿"],[1e4,"万"]])if(Math.abs(value)>=scale)return fmt(value/scale,2)+label;
 return fmt(value,2);
}
function topic(metric){return metric.topic}
function strengthProfile(id){
 const mode=strengthMode();
 const introductions=["了解人口规模与城市化程度。","结合经济总量、人均水平与产业结构阅读。","查看制造业规模及其在经济中的占比。","观察研发投入、人才与数字化覆盖。","查阅已收录的公开国防支出口径。","了解能源供给、用电与资源依赖。","查看农业生产与基本服务覆盖。","了解交通、通信及基础服务条件。"];
 return strength.domains.map((d,n)=>{
  const entries=Object.entries(strength.metrics).filter(([k,m])=>m.domain===n),primary=entries.find(([k])=>k===params.get('m'))||entries.find(([k])=>k===domainPrimary[n]&&strengthPoint(id,k,mode))||entries.find(([k])=>strengthPoint(id,k,mode));
  const table=rows=>`<div class="table"><table><thead><tr><th>关键指标</th><th>${mode==='latest'?'最新观测':esc(mode)+'年观测'}</th><th>年份</th><th>国家排名¹</th></tr></thead><tbody>${rows.map(([k,m])=>{
   const p=strengthPoint(id,k,mode),r=strengthRank(id,k,mode),count=strengthRanks(k,mode).length;
   const absent=!p&&mode!=="latest"?strengthObservation(id,k,mode):null;
   const detail=absent?.reason||absent?.flag?`<button class="link" data-strength-proof="${k}" data-year="${mode}">${absent.status} · 说明</button>`:'<span class="missing-value">暂无数据</span>';
   return `<tr ${params.get('m')===k?'class="focus"':''}><th scope="row">${esc(m.label)}</th><td>${p?`<button class="link" data-strength-proof="${k}" data-year="${p.year}" aria-label="查看${esc(m.label)}的数值、口径与来源">${strengthDisplay(p.value)} <small>${esc(m.unit)}</small>${estimateLabel(p.flag)}${p.flag?' *':''}</button>`:detail}${reviewHtml(id,k,p?.year||mode)}</td><td>${p?.year||(absent?mode:'—')}</td><td>${r?`<a href="${strengthRankingUrl(id,k)}">${r.rank}<small> / ${count}</small></a>`:p?'未纳入':'—'}</td></tr>`;
  }).join('')}</tbody></table></div>`;
  const core=[],groups={};
  for(const row of entries){const m=row[1];if(m.core)core.push(row);else (groups[topic(m)]??=[]).push(row)}
  const missing=strength.audit.filter(a=>a.domain===d&&!a.id);
  return `<article id="domain-${n}" class="strength-domain"><header class="domain-heading"><div><span class="section-number">${numberTag(n+1)}</span><h3>${esc(d)}</h3><p class="note">${typeof domainBrief==="function"?esc(domainBrief(id,n)):introductions[n]}</p></div><a href="${strengthRankingUrl(id,primary?.[0]||domainPrimary[n]||entries[0]?.[0])}">查看指标排名 ↗</a></header>
  ${core.filter(([k,m])=>m.unit==="%"&&/占|覆盖|接入率|使用率/.test(m.label)).map(([k,m])=>{
    const p=strengthPoint(id,k,mode);
    if(!p||p.value<0||p.value>100)return "";
    return `<label class="domain-share">${esc(m.label)} · ${p.year} 年 <meter min="0" max="100" value="${p.value}"></meter> ${fmt(p.value,2)}%${estimateLabel(p.flag)}</label>`;
  }).join("")}
  <div class="domain-body"><div style="min-width:0">${table(core)}${Object.entries(groups).map(([label,rows])=>`<details class="more-metrics" ${rows.some(([k])=>k===params.get("m"))?"open":""}><summary>${label} · ${rows.length} 项</summary>${table(rows)}</details>`).join("")}</div>
  <figure class="domain-trend" data-key="${esc(primary?.[0]||domainPrimary[n])}"></figure></div>
  <div class="controls domain-links"><a href="#summaryTitle" class="domain-return">返回概览 ↑</a>
  ${geo[id]?.[0]?`<a href="${route("world",{id,focus:1,m:primary?.[0]||domainPrimary[n],y:mode})}">地图与国内分布 ↗</a>`:""}
  ${[0,7].includes(n)?`<a href="districts.html?id=${id}">地区人口与交通 ↗</a>`:""}
  ${typeof PROFILES!=="undefined"&&PROFILES[id]?`<a href="${route("profile",{id,view:"study"})}">本国专题 ↗</a>`:""}</div>
  ${typeof directoryDomainLinks==="function"?directoryDomainLinks(id,n):""}
    ${missing.length?`<details class="pending-metrics"><summary>${missing.length} 项指标待补充</summary><p class="note">${missing.map(a=>esc(a.label)).join('、')}。当前未接入数据。</p></details>`:''}</article>`;
 }).join('');
}
function strengthOverview(id){
 const mode=strengthMode();
 const selected=['SP.POP.TOTL','NY.GDP.MKTP.CD','NY.GDP.PCAP.CD','GB.XPD.RSDV.GD.ZS'].filter(k=>strength.metrics[k]);
 const available=Object.keys(strength.metrics).filter(k=>strengthPoint(id,k,mode)).length;
 return `<section class="country-summary" aria-labelledby="summaryTitle"><div class="caption"><h2 id="summaryTitle">国家概览</h2><span class="note">已收录 ${available} / ${Object.keys(strength.metrics).length} 项关键指标</span></div><div class="headline-metrics">${selected.map(k=>{
  const m=strength.metrics[k],p=strengthPoint(id,k,mode),r=strengthRank(id,k,mode);
  return `<article><h3>${esc(m.label)}</h3><div class="headline-value">${p?`<button class="link" data-strength-proof="${k}" data-year="${p.year}">${strengthDisplay(p.value)}</button>`:'—'}</div><div class="note">${esc(m.unit)}${p?' · '+p.year+' 年'+estimateLabel(p.flag):''}</div><p class="metric-context">${r?`已收录国家第 <strong>${r.rank}</strong> 位 <span>/ ${strengthRanks(k,mode).length}</span>`:p?'该条目未纳入国家排名':'当前暂无数据'}</p></article>`;
 }).join('')}</div><p class="reading-note">¹ 排名按数值从大到小，仅涵盖有数据的已收录国家，${mode==='latest'?'各国观测年份可能不同。':'当前采用同年观测。'}数值大小不代表优劣。点击数值查看完整精度、口径与来源。<a href="guide.html#coverage">查看样本收录范围</a>。</p></section>`;
}
function bindStrengthProof(root){root.querySelectorAll('[data-strength-proof]').forEach(b=>b.onclick=()=>proof(b.dataset.strengthProof,currentCode,+b.dataset.year))}
function commonStrengthYear(selected,key){
 const lists=selected.map(id=>Object.keys(obs[id]?.[key]||{}).filter(y=>strengthPoint(id,key,y)).map(Number));
 return lists.length?lists[0].filter(y=>lists.every(a=>a.includes(y))).sort((a,b)=>b-a)[0]:undefined
}
