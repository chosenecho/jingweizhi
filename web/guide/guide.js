"use strict";
mount("guide");
const {files,summary,cases,exclusions}=LIBRARY,T=summary.tables;
const byFile=Object.fromEntries(files.map(f=>[f.file,f]));
const ext=file=>file.split(".").at(-1).toUpperCase();
const size=n=>n>=(1<<20)?fmt(n/1048576,1)+" MiB":fmt(n/1024,1)+" KiB";
function grid(header,rows,title=""){
 return `<table>${title?`<caption>${esc(title)}</caption>`:""}<thead><tr>${header.map(n=>`<th scope="col">${esc(n)}</th>`).join("")}</tr></thead><tbody>${rows.length?rows.join(""):`<tr><td colspan="${header.length}">没有匹配的记录</td></tr>`}</tbody></table>`
}
function cols(a,number=false){return a.map(s=>`<td${number?' class="n"':""}>${esc(s)}</td>`).join("")}
function groupMenu(id,label,items){
 $(id).innerHTML=opt([["",label],...[...new Set(items)].map(v=>[v,v])],"")
}
$("quick").innerHTML=[["atlas.sqlite","SQLite 基础库"],["resilience.gpkg","GIS 图层包"],["national_detail.csv","本国专题明细"],["international.csv","基础跨国观测表"]].map(([file,title],i)=>`<a class="btn ${i?"":"primary"}" href="${file}" download>${title} ↓<small>${size(byFile[file].bytes)}　·　${ext(file)}</small></a>`).join("");
groupMenu("fileType","全部分类",files.map(f=>f.type));groupMenu("format","全部格式",files.map(f=>ext(f.file)));
function listFiles(){
 const search=norm($("findFile").value),type=$("fileType").value,format=$("format").value;
 let items=files.filter(f=>norm([f.title,f.file,f.type].join(" ")).includes(search)&&(!type||f.type===type)&&(!format||ext(f.file)===format));
 $("resultCount").textContent=`${items.length} / ${files.length} 项`;
 $("fileTable").innerHTML=grid(["内容与文件名","分类","格式","大小","校验"],items.map(f=>`<tr><th class="wrap" scope="row">${download(f.file,f.title)}<small>${esc(f.file)}</small></th>${cols([f.type,ext(f.file)])}<td class="n">${size(f.bytes)}</td><td class="digest"><button data-digest="${esc(f.file)}" aria-label="查看 ${esc(f.file)} 的 SHA-256">${f.sha256.slice(0,8)}…</button></td></tr>`));
 $("fileTable").scrollTop=0
}
$("fileTable").onclick=e=>{const k=e.target.closest("[data-digest]")?.dataset.digest,f=byFile[k];if(f)overlay(f.title,`<p>${esc(k)}　·　${fmt(f.bytes)} 字节</p><h3>SHA-256</h3><p><code>${esc(f.sha256)}</code></p><p>${download(k,"下载文件")}</p>`)};
$("findFile").oninput=debounce(listFiles,80);$("fileType").onchange=$("format").onchange=listFiles;
$("showTif").onclick=()=>{$("findFile").value="";$("fileType").value="";$("format").value="TIF";listFiles()};
listFiles();
$("summary").innerHTML=[[T.entity,"个国家和地区条目"],[T.observation,"条跨国观测"],[T.national_profile,"个本国专题"],[T.national_value,"条专题观测"]].map(([v,t])=>`<div><span class="stat">${fmt(v)}</span>${t}</div>`).join("");
const onlyStat=ids.filter(i=>!geo[i][0]&&obs[i]);
$("extent").textContent=`${summary.map_units} 个条目有独立地图图形，${summary.statistical_units} 个有跨国统计，基础库涉及 ${T.metric} 项指标。${ids.filter(i=>geo[i][0]&&!obs[i]).length} 个有图形的条目没有单列跨国年度观测，部分仍有分区人口格网。${onlyStat.map(i=>ent[i][0]+"（"+i+"）").join("、")}有统计，世界概览未收录独立边界。直布罗陀可在地区地图中单独查看。`;
$("yearCount").innerHTML=years.map(y=>`<div class="year-row"><span>${y}</span><div><i style="width:${totals[y]/Math.max(...Object.values(totals))*100}%"></i></div><b>${fmt(totals[y])}</b></div>`).join("");
$("countryScope").textContent=`每个专题均有 15 个领域的研究说明。${fmt(T.national_series)} 项本国指标中，${fmt(summary.national_full)} 项完整覆盖 2021 至 2025 年。另收录 ${fmt(summary.national_latest)} 条标为 2026 年的观测。`;
$("countryLinks").innerHTML=focusIds.map(i=>`<a href="profile.html?id=${i}">${esc(PROFILES[i].title)}</a>`).join("");
$("topicStats").innerHTML=grid(["专题","指标","完整五年","观测","案例","来源"],focusIds.map(i=>{const r=PROFILES[i];return `<tr><th scope="row"><a href="profile.html?id=${i}">${esc(r.title)} · ${i}</a></th>${cols([r.count,r.full,r.observations,r.cases,r.sources].map(n=>fmt(n)),true)}</tr>`}));
const dictionary=Object.values(metrics).map(m=>{const key=strength.metrics[m.id];return {...m,section:key?strength.domains[key.domain]+' · '+topic(key):domains[m.domain-1],label:key?.label||m.label}});
groupMenu("whichDomain","全部领域",dictionary.map(m=>m.section));groupMenu("whichSource","全部跨国来源",Object.values(metrics).map(m=>m.source));
function listMetrics(){
 const d=$("whichDomain").value,s=$("whichSource").value,q=norm($("findMetric").value);
 let ms=dictionary.filter(m=>(!d||m.section===d)&&(!s||m.source===s)&&norm([m.label,m.id,m.en,m.section,m.source,m.provider].join(" ")).includes(q)).sort((a,b)=>a.domain-b.domain||collator.compare(a.label,b.label));
 $("metricCount").textContent=ms.length+" / "+dictionary.length+" 项";
 $("glossary").innerHTML=grid(["名称和来源代码","领域","来源","单位",...years,"查看"],ms.map(m=>`<tr><th scope="row" class="wrap"><button data-code="${esc(m.id)}">${esc(m.label)}</button><small>${esc(m.id)}</small></th>${cols([m.section,m.source,m.unit])}${cols(years.map(y=>m.counts[y]||"—"),true)}<td><a href="${route(strength.metrics[m.id]?"rankings":"index",{m:m.id,y:Math.max(...Object.keys(m.counts))})}">${strength.metrics[m.id]?"排名":"地图"} →</a></td></tr>`));
 $("glossary").scrollTop=0
}
$("glossary").onclick=e=>{const key=e.target.closest("[data-code]")?.dataset.code;if(key)proof(key)};
$("findMetric").oninput=debounce(listMetrics,90);$("whichSource").onchange=$("whichDomain").onchange=listMetrics;listMetrics();
$("excludedCount").textContent=exclusions.length+" 个候选指标未纳入";
$("excluded").innerHTML=grid(["候选指标","代码","原因","来源"],exclusions.map(r=>`<tr>${cols([r[2],r[0],r[6]])}<td>${link(r[10],"查看")}</td></tr>`));
$("layers").innerHTML=grid(["图层 · GeoJSON","GeoPackage 表名","要素数","几何类型","字段"],LAYERS_INDEX.layers.map(([k,layer,n,type,bytes,fields])=>`<tr><th scope="row" class="wrap">${download(k+".geojson",byFile[k+".geojson"].title)}</th><td><code>${esc(layer)}</code></td><td class="n">${fmt(n)}</td><td>${esc(type)}</td><td><button data-layer="${k}">${fields.split(" ").length} 个字段</button></td></tr>`));
$("layers").onclick=e=>{const k=e.target.closest("[data-layer]")?.dataset.layer;if(!k)return;
 const r=LAYERS_INDEX.layers.find(a=>a[0]===k);
 overlay(byFile[k+".geojson"].title,`<p>${esc(r[1])} · ${esc(r[3])} · ${fmt(r[2])} 个要素</p><p>${r[5].split(" ").map(a=>`<code>${esc(a)}</code>`).join("　")}</p><p>${download(k+".geojson","导出 GeoJSON")}</p>`)};
$("splitNote").textContent=`分区图层由世界概览衍生，不能相加。${LAYERS_INDEX.unassigned.roads} 条公路原线和 ${LAYERS_INDEX.unassigned.railroads} 条铁路原线未分到区域，仍保留在概览中。边界重合线可能在两侧出现。`;
$("population").innerHTML=[["日本国势调查",122972528],["世界银行 WDI",obs.JPN["SP.POP.TOTL"][2025]],["WorldPop 格网合计",123434903]].map(([k,v])=>`<div class="pop"><span>${k}</span><b>${fmt(v)} 人</b></div>`).join("");

$("caseEntity").innerHTML=opt([["","全部国家"],...focusIds.map(i=>[i,PROFILES[i].title])],"");
let page=0,found=[];
function renderCases(){
 const count=6,end=Math.max(1,Math.ceil(found.length/count));
 $("caseCount").textContent=`${found.length} / ${cases.length} 例`;
 $("caseCards").innerHTML=found.slice(page*count,(page+1)*count).map(c=>`<article class="card"><div class="eyebrow"><a href="profile.html?id=${c.entity}#eventPane">${esc(PROFILES[c.entity].title)}</a>　·　${esc(c.date)}</div><h3>${esc(c.name)}</h3><p>${esc(c.text)}</p>${c.limit?`<p class="note">${esc(c.limit)}</p>`:""}<details><summary>核对出处 · ${c.sources.length} 份</summary>${c.sources.map(sourceItem).join("")}</details></article>`).join("")||'<p class="empty">没有匹配案例</p>';
 $("pager").innerHTML=found.length>count?`<button data-next="-1" ${page===0?"disabled":""}>← 上一页</button><span>${page+1} / ${end}</span><button data-next="1" ${page+1===end?"disabled":""}>下一页 →</button>`:"";
 $("casesExport").disabled=!found.length
}
function searchCases(){
 const i=$("caseEntity").value,q=norm($("caseSearch").value);
 page=0;found=cases.filter(c=>(!i||c.entity===i)&&norm([PROFILES[c.entity].title,c.entity,c.name,c.date,c.text,c.limit].join(" ")).includes(q)).sort((a,b)=>focusIds.indexOf(a.entity)-focusIds.indexOf(b.entity));renderCases()
}
$("caseSearch").oninput=debounce(searchCases,90);$("caseEntity").onchange=searchCases;
$("pager").onclick=e=>{const b=e.target.closest("button");if(b&&!b.disabled){page+=+b.dataset.next;renderCases();$("cases").scrollIntoView({block:"start"})}};
$("casesExport").onclick=()=>saveCsv("cases.csv",["代码","国家","观察期","案例","内容","边界","来源"],found.map(c=>[c.entity,PROFILES[c.entity].title,c.date,c.name,c.text,c.limit,c.sources.map(s=>s.url).join(" ")]));
searchCases();
$("sourceStats").textContent=`跨国与日本主流程登记 ${fmt(summary.inputs)} 份文件指纹。另按专题汇总 ${fmt(T.national_source)} 条出处，其中 ${fmt(summary.with_hash)} 条有原件校验值。两组存在重叠。网页人工查阅项和未保存原件的条目不能用散列复核内容。`;
const deltaLabels={added:"新增",removed:"本版未收录",revision:"数值变动",precision:"数值精度差异",reference_or_unit:"出处或口径变更",unchanged:"一致"};
$("delta").textContent="与基线比对，"+Object.entries(summary.changes).map(([k,v])=>deltaLabels[k]+" "+fmt(v)+" 条").join("，")+"。浮点精度差异按相对 10⁻¹⁰ 或绝对 10⁻¹² 容差标记。";
$("countryNotices").innerHTML=focusIds.filter(i=>licenseNotice(i)).map(i=>`<p><a href="profile.html?id=${i}">${esc(PROFILES[i].title)}</a>　${licenseNotice(i)}</p>`).join("");
$("worldpop").innerHTML='Bondarenko 等（2025），WorldPop，英国南安普顿大学，<a href="https://hub.worldpop.org/geodata/summary?id=80031">2015–2030 人口格网数据系列</a>，<a href="https://doi.org/10.5258/SOTON/WP00845">DOI 10.5258/SOTON/WP00845</a>。采用 R2025A v1 的联合国调整版 1 公里约束格网。地区地图按像元中心汇总 2020 至 2026 年可用分国文件，2026 年为模型推算。日本详图另以 2025 年原始估计生成分级着色。使用前请查阅 <a href="https://www.worldpop.org/faq/">WorldPop 许可说明</a>，包括 CC BY 4.0 及特定衍生资料的 ODbL 条款。';
if(location.hash){
 const target=$(location.hash.slice(1));if(target)requestAnimationFrame(()=>target.scrollIntoView({block:"start"}))
}
