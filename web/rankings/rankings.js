"use strict";
mount("rankings");
let rankLocal,sample,rankKey,rankMode,rankFocus,rankRows,comparisonIds,rankExcluded,rankNoted;
$("rankSearch").autocomplete="off";
$("strengthMetric").innerHTML=strengthOptions();
$("rankScope").textContent=strength.scope;
$("rankTable").insertAdjacentHTML("afterend",'<section id="rankExcluded" hidden></section>');
$("rankSummary").insertAdjacentHTML("afterend",`<div id="rankActions" class="controls">
 <button id="rankRecent"></button><button id="rankLatest">改用最新可得（可能混年）</button>
 <button id="rankOnly"></button><button id="rankClear">清除搜索</button><button id="rankUnfocus">取消关注</button></div>`);
function rankingRender(){
 const m=known(strength.metrics,rankKey)?strength.metrics[rankKey]:null;
 $("rankNeighbors").replaceChildren();
 $("rankArea").disabled=!m;
 $("unsupportedRank")?.remove();
 for(const control of ["rankExport","rankProof","strengthYear","rankSearch"])$(control).disabled=!m;
 if(!m){
  const label=known(metrics,rankKey)?metrics[rankKey].label:rankKey;
  const option=new Option("暂不支持排名 · "+label,rankKey,false,true);
  option.id="unsupportedRank";option.disabled=true;
  $("strengthMetric").prepend(option);
  $("strengthYear").replaceChildren(new Option(rankMode==="latest"?"最新可得":rankMode+" 年",rankMode));
  $("rankSummary").textContent=`请求的指标「${label}」未纳入国家排名，未使用其他指标代替。可切换至已收录指标。`;
  $("rankTable").replaceChildren();
  $("rankExcluded").hidden=true;$("rankActions").hidden=true;
  return;
 }
 const q=$("rankSearch").value;
 sample=rankSample(rankKey,rankMode,rankFocus,rankLocal);
 $("rankArea").innerHTML=rankScopeOptions(sample);
 $("rankArea").disabled=!sample.area;
 const rows=sample.rows, years=m.years.slice().reverse();
 rankRows=rows.filter(r=>matches(q,[r.id]).length);
 const latest=rankMode==="latest", unavailable=!latest&&!rows.length;
 const choices=years.map(y=>[y,y+" 年"]);
 if(unavailable&&!years.includes(+rankMode))choices.unshift([rankMode,rankMode+" 年（无观测）"]);
 $("strengthYear").innerHTML=opt([["latest","最新可得（年份可能不同）"],...choices],rankMode);
 $("strengthMetric").value=rankKey;
 const ys=[...new Set(rows.map(r=>r.year))].sort();
 const period=latest?`最新可得数据排名（年份可能不同） · ${ys.join("、")}`:`${rankMode} 年同年排名`;
 const missing=unavailable?`无有效观测。可选年份：${years.join("、")||"无"}。`:"";
 const ranked=new Set(rows.map(r=>r.id));
 const absent=sample.countries.filter(id=>!ranked.has(id)).flatMap(id=>{
  const point=strengthPoint(id,rankKey,rankMode);
  if(point&&isLocalEstimate(point.flag))return [{id,year:point.year,flag:point.flag,status:"按口径排除",reason:"自建模型估算不参与排名",model:true}];
  return latest?[]:[strengthObservation(id,rankKey,rankMode)];
 });
 rankExcluded=absent.filter(r=>r.reason&&matches(q,[r.id]).length);
 rankNoted=absent.filter(r=>!r.reason&&r.flag&&matches(q,[r.id]).length);
 const excludedCount=absent.filter(r=>r.reason).length;
 const breakdown=latest?`自建模型估算排除 ${excludedCount} 个，不回填往年读数。`:`${m.years.includes(+rankMode)?"缺测":"该年无值"} ${absent.length-excludedCount} 个，按口径排除 ${excludedCount} 个。`;
 let focusNote="";
 if(rankFocus&&!ranked.has(rankFocus)){
  const observation=absent.find(r=>r.id===rankFocus);
  const why=observation?[observation.status,observation.reason,observation.flag].filter(Boolean).join(" · "):
   strength.countries.includes(rankFocus)?"无有效观测":"不在排名国家范围内";
  focusNote=`${ent[rankFocus][0]}未列入本次排名（${why}）。`;
 }
 $("rankSummary").textContent=`${sample.label} · ${m.label} · ${m.unit} · ${period} · ${missing}有效国家样本 ${rows.length} / ${sample.countries.length}，当前显示 ${rankRows.length} 个。${breakdown}${focusNote}并列按 1、2、2、4 排名。搜索不改变原排名。`;
 $("rankExcluded").hidden=!rankExcluded.length&&!rankNoted.length;
 $("rankExcluded").innerHTML=rankExcluded.length?'<h3>按口径排除</h3><p>以下记录随 CSV 导出，排名和数值留空。</p><ul>'+
  rankExcluded.map(r=>`<li>${esc(ent[r.id][0])} · ${esc(r.reason)} · ${esc(r.flag)}${r.model?`<button data-model-id="${r.id}" data-year="${r.year}">查看 ${r.year} 年估算值</button>`:""}</li>`).join("")+'</ul>':"";
 $("rankExcluded").querySelectorAll("[data-model-id]").forEach(b=>b.onclick=()=>proof(rankKey,b.dataset.modelId,+b.dataset.year));
 if(rankNoted.length)$("rankExcluded").insertAdjacentHTML("beforeend",`<h3>缺测但有原表说明</h3><p>以下记录随 CSV 导出，排名和数值留空。</p><ul>${rankNoted.map(r=>`<li>${esc(ent[r.id][0])} · ${esc(r.flag)}${reviewHtml(r.id,rankKey,rankMode)}</li>`).join("")}</ul>`);
 $("rankRecent").hidden=!unavailable||!years.length;
 $("rankRecent").textContent=`改用最近年份（${years[0]} 年）`;
 $("rankRecent").onclick=()=>{rankMode=String(years[0]);rankingRender()};
 $("rankLatest").hidden=!unavailable;
 $("rankClear").hidden=!q;
 $("rankOnly").hidden=!rankFocus||q===rankFocus;
 $("rankOnly").textContent=rankFocus?`仅看${ent[rankFocus][0]}`:"";
 $("rankUnfocus").hidden=!rankFocus;
 $("rankActions").hidden=!rankFocus&&!q&&!unavailable;
 const context={m:rankKey,y:rankMode};
 const map=route("world",{...context,...(rankFocus?{id:rankFocus}:{}),...(sample.local?{area:"region"}:{})});
 $("mainNav").querySelector('[href^="world.html"]').href=map;
 $("rankNeighbors").innerHTML=`<a class="btn" href="${esc(map)}">在地图查看</a>`+
  (sample.current?`<button id="rankLocate">定位${esc(ent[rankFocus][0])} · 第 ${sample.current.rank} 名</button>`+
   sample.neighbors.map(r=>`<button data-read="${r.id}" aria-pressed="${r.id===rankFocus}">${r.rank} · ${esc(ent[r.id][0])}</button>`).join(""):"");
 if($("rankLocate"))$("rankLocate").onclick=()=>{
  $("rankSearch").value="";rankingRender();
  $("rankTable").querySelector('[aria-current]')?.scrollIntoView({block:"center"});
 };
 $("rankNeighbors").querySelectorAll("[data-read]").forEach(b=>b.onclick=()=>{
  const r=sample.rows.find(r=>r.id===b.dataset.read);proof(rankKey,r.id,r.year);
 });
 const domain="#domain-"+m.domain;
 const action=id=>rankFocus&&rankFocus!==id?
  `<a href="${esc(rankPair(rankFocus,id,rankKey,rankMode))}">与${esc(ent[rankFocus][0])}对照</a>`:
  `<button data-focus="${id}" ${rankFocus?"disabled":""}>${rankFocus?"当前国家":"设为当前"}</button>`;
 $("rankTable").innerHTML='<table><thead><tr><th>排名</th><th>国家</th><th>数值</th><th>单位</th><th>观测年份</th><th>原表状态与脚注</th><th>比较</th></tr></thead><tbody>'+rankRows.map(r=>`<tr ${r.id===rankFocus?'aria-current="true" class="rank-focus" style="outline:2px solid currentColor;outline-offset:-2px"':''}><td>${r.rank}</td><td><a href="${esc(route('profile',{id:r.id,...context})+domain)}">${esc(ent[r.id][0])}</a></td><td><button class="link" data-id="${r.id}" data-year="${r.year}">${fmt(r.value,10)}</button></td><td>${esc(m.unit)}</td><td>${r.year}</td><td>${esc(r.flag)||'—'}${reviewHtml(r.id,rankKey,r.year)}</td><td>${action(r.id)}</td></tr>`).join("")+'</tbody></table>';
 $("rankTable").querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>proof(rankKey,b.dataset.id,+b.dataset.year));
 $("rankTable").querySelectorAll("[data-focus]").forEach(b=>b.onclick=()=>{
  rankFocus=b.dataset.focus;$("rankSearch").value="";rankingRender();
 });
 const state={...context,...(sample.local?{area:"region"}:{}),...(q?{q}:{}),...(rankFocus?{focus:rankFocus}:{}),...(comparisonIds?{ids:comparisonIds}:{})};
 const id=rankRows.length===1?rankRows[0].id:rankFocus;
 const ids=comparisonIds||(id?[...new Set([id,"JPN","USA"])].join(","):"");  const compareContext={...(ids?{ids}:{}),...context,...(rankMode==="latest"?{from:"latest"}:{})};
 $("mainNav").querySelector('[href^="profile.html"]').href=route("profile",{...(id?{id}:{}),...context})+domain;
 $("mainNav").querySelector('[href^="compare.html"]').href=route("compare",compareContext);
 const url=route("rankings",state);
 $("mainNav").querySelector('[href^="rankings.html"]').href=url;
 if(new URL(url,location.href).search!==location.search)history.replaceState(history.state,"",url+location.hash);
}
function restoreRanking(){
 const p=new URLSearchParams(location.search),id=p.get("focus")?.toUpperCase();
 rankLocal=p.get("area")==="region";
 rankFocus=known(ent,id)?id:"";
 comparisonIds=(p.get("ids")||"").split(",").filter(code=>known(ent,code)).slice(0,8).join(",");
 rankKey=p.get("m")??"SP.POP.TOTL";
 rankMode=/^\d{4}$/.test(p.get("y"))?p.get("y"):"latest";
 $("rankSearch").value=p.get("q")||"";
 rankingRender();
}
$("rankArea").onchange=()=>{rankLocal=$("rankArea").value==="region";rankingRender()};
$("strengthMetric").onchange=()=>{rankKey=$("strengthMetric").value;rankingRender()};
$("strengthYear").onchange=()=>{rankMode=$("strengthYear").value;rankingRender()};
$("rankLatest").onclick=()=>{rankMode="latest";rankingRender()};
$("rankOnly").onclick=()=>{$("rankSearch").value=rankFocus;rankingRender()};
$("rankClear").onclick=()=>{$("rankSearch").value="";rankingRender()};
$("rankUnfocus").onclick=()=>{rankFocus="";rankingRender()};
$("rankSearch").oninput=rankingRender;
$("rankProof").onclick=()=>proof(rankKey);
$("rankExport").onclick=()=>{
 const m=strength.metrics[rankKey],count=sample.rows.length;
 saveCsv('ranking.csv',['排名','代码','国家','数值','单位','观测年份','状态与脚注','模式','来源','指标代码','指标','状态','排除原因','有效国家样本','排名国家总数','来源机构','许可','许可链接','排名范围',...reviewColumn([rankKey])],
  [...rankRows,...rankExcluded,...rankNoted].map(r=>[r.rank,r.id,ent[r.id][0],r.value,m.unit,r.year??rankMode,r.flag,rankMode,metrics[rankKey].url,
   rankKey,m.label,r.status??(r.value===0?"有值（零值）":"有值"),r.reason,count,sample.countries.length,
   metrics[rankKey].provider,metrics[rankKey].terms,metrics[rankKey].terms_url,sample.label,...reviewColumn([rankKey],r.id,r.year??rankMode)]));
};
restoreRanking();
// History traversal may restore native form values after popstate.
window.addEventListener("popstate",()=>setTimeout(restoreRanking,0));
window.addEventListener("pageshow",event=>{
 const locate=!event.persisted&&!location.hash&&performance.getEntriesByType("navigation")[0]?.type==="navigate";
 setTimeout(()=>{
  restoreRanking();
  if(locate)$("rankTable").querySelector('[aria-current]')?.scrollIntoView({block:"center",inline:"nearest"});
 },0);
});
$("strengthAudit").innerHTML='<table><thead><tr><th>领域</th><th>指标</th><th>处理</th><th>有值实体</th><th>有值国家</th><th>年份</th></tr></thead><tbody>'+strength.audit.map(a=>`<tr><td>${esc(a.domain)}</td><td>${esc(a.label)}</td><td>${a.decision}</td><td>${a.entities}</td><td>${a.countries}</td><td>${a.years.join('、')||'—'}</td></tr>`).join('')+'</tbody></table>';




