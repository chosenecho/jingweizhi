"use strict";
mount("rankings");
let rankKey,rankMode,rankFocus,rankRows,comparisonIds;
$("rankSearch").autocomplete="off";
$("strengthMetric").innerHTML=strengthOptions();
$("rankScope").textContent=strength.scope;
$("rankSummary").insertAdjacentHTML("afterend",`<div id="rankActions" class="controls">
 <button id="rankRecent"></button><button id="rankLatest">改用最新可得（可能混年）</button>
 <button id="rankOnly"></button><button id="rankClear">清除搜索</button><button id="rankUnfocus">取消关注</button></div>`);
function rankingRender(){
 const m=strength.metrics[rankKey], q=$("rankSearch").value;
 const rows=m.rankings[rankMode]||[], years=m.years.slice().reverse();
 rankRows=rows.filter(r=>matches(q,[r.id]).length);
 const latest=rankMode==="latest", unavailable=!latest&&!rows.length;
 const choices=years.map(y=>[y,y+" 年"]);
 if(unavailable&&!years.includes(+rankMode))choices.unshift([rankMode,rankMode+" 年（无观测）"]);
 $("strengthYear").innerHTML=opt([["latest","最新可得（年份可能不同）"],...choices],rankMode);
 $("strengthMetric").value=rankKey;
 const ys=[...new Set(rows.map(r=>r.year))].sort();
 const period=latest?`最新可得数据排名（年份可能不同） · ${ys.join("、")}`:`${rankMode} 年同年排名`;
 const missing=unavailable?`无有效观测。可选年份：${years.join("、")||"无"}。`:"";
 const focusNote=rankFocus&&!rows.some(r=>r.id===rankFocus)?`${ent[rankFocus][0]}未列入本次排名。`:"";
 $("rankSummary").textContent=`${m.label} · ${m.unit} · ${period} · ${missing}有值国家 ${rows.length} 个，当前显示 ${rankRows.length} 个。${focusNote}并列按 1、2、2、4 排名。搜索不改变原排名。`;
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
 $("rankTable").innerHTML='<table><thead><tr><th>排名</th><th>国家</th><th>数值</th><th>单位</th><th>观测年份</th><th>原表状态与脚注</th></tr></thead><tbody>'+rankRows.map(r=>`<tr ${r.id===rankFocus?'aria-current="true" class="rank-focus" style="outline:2px solid currentColor;outline-offset:-2px"':''}><td>${r.rank}</td><td><a href="${esc(route('profile',{id:r.id,...context}))}">${esc(ent[r.id][0])}</a></td><td><button class="link" data-id="${r.id}" data-year="${r.year}">${fmt(r.value,10)}</button></td><td>${esc(m.unit)}</td><td>${r.year}</td><td>${esc(r.flag)||'—'}</td></tr>`).join("")+'</tbody></table>';
 $("rankTable").querySelectorAll('[data-id]').forEach(b=>b.onclick=()=>proof(rankKey,b.dataset.id,+b.dataset.year));
 const state={...context,...(q?{q}:{}),...(rankFocus?{focus:rankFocus}:{}),...(comparisonIds?{ids:comparisonIds}:{})};
 const id=rankRows.length===1?rankRows[0].id:rankFocus;
 const ids=comparisonIds||(id?[...new Set([id,"JPN","USA"])].join(","):"");  const compareContext={...(ids?{ids}:{}),...context,...(rankMode==="latest"?{from:"latest"}:{})};
 $("mainNav").querySelector('[href^="profile.html"]').href=route("profile",{...(id?{id}:{}),...context});
 $("mainNav").querySelector('[href^="compare.html"]').href=route("compare",compareContext);
 const url=route("rankings",state);
 $("mainNav").querySelector('[href^="rankings.html"]').href=url;
 if(new URL(url,location.href).search!==location.search)history.replaceState(history.state,"",url+location.hash);
}
function restoreRanking(){
 const p=new URLSearchParams(location.search),id=p.get("focus")?.toUpperCase();
 rankFocus=known(ent,id)?id:"";
 comparisonIds=(p.get("ids")||"").split(",").filter(code=>known(ent,code)).slice(0,8).join(",");
 rankKey=known(strength.metrics,p.get("m"))?p.get("m"):"SP.POP.TOTL";
 rankMode=/^\d{4}$/.test(p.get("y"))?p.get("y"):"latest";
 $("rankSearch").value=p.get("q")||"";
 rankingRender();
}
$("strengthMetric").onchange=()=>{rankKey=$("strengthMetric").value;rankingRender()};
$("strengthYear").onchange=()=>{rankMode=$("strengthYear").value;rankingRender()};
$("rankLatest").onclick=()=>{rankMode="latest";rankingRender()};
$("rankOnly").onclick=()=>{$("rankSearch").value=rankFocus;rankingRender()};
$("rankClear").onclick=()=>{$("rankSearch").value="";rankingRender()};
$("rankUnfocus").onclick=()=>{rankFocus="";rankingRender()};
$("rankSearch").oninput=rankingRender;
$("rankProof").onclick=()=>proof(rankKey);
$("rankExport").onclick=()=>saveCsv('ranking.csv',['排名','代码','国家','数值','单位','观测年份','状态与脚注','模式','来源'],rankRows.map(r=>[r.rank,r.id,ent[r.id][0],r.value,strength.metrics[rankKey].unit,r.year,r.flag,rankMode,metrics[rankKey].url]));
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




