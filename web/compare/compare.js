"use strict";
mount("compare");
const palette=["#00685d","#c5682c","#465b9d","#a43462","#49812f","#8b56a7","#94581f","#247b9d"];
const presets=[
 ["首批五国","JPN USA KOR PHL ISR"],["亚太地区","JPN KOR PHL AUS NZL SGP MYS IDN"],
 ["东南亚","PHL SGP MYS IDN THA VNM KHM LAO"],["北美与南美","CAN USA MEX BRA ARG CHL COL PER"],
 ["欧洲","GBR DEU FRA ITA ESP POL SWE NLD"],["非洲","ZAF EGY KEN MAR NGA GHA ETH TZA"],
 ["西亚与南亚","ISR JOR TUR SAU ARE IND PAK BGD"],["七国集团","JPN USA GBR FRA DEU CAN ITA"]];
const clean=s=>[...new Set(s.split(/[,\s]+/).filter(i=>known(ent,i)))].slice(0,8);
let chosen=clean(params.get("ids")||"");if(!chosen.length)chosen=clean(presets[0][1]);
let measure=currentMetric,year=params.has("y")?currentYear:+Object.keys(metrics[measure].counts).at(-1);
let model=MODELS[0],weights=model.groups.map(()=>5),scoreYear=2024;

function makeTable(header,body){return `<table><thead><tr>${header.map(h=>`<th scope="col">${esc(h)}</th>`).join("")}</tr></thead><tbody>${body.join("")}</tbody></table>`}
function firstColumn(id){
 return `<th scope="row"><a href="${route('profile',{id})}">${esc(ent[id][0])}</a><small>${id}</small></th>`
}
function valueButton(i,k,y){
 const value=obs[i]?.[k]?.[y];
 return value==null?"—":`<button class="link" data-iso="${i}" data-key="${k}" data-y="${y}" aria-label="${esc(ent[i][0])} ${y} ${esc(metrics[k].label)} ${fmt(value,8)} 详情">${fmt(value,4)}${flags[i]?.[k]?.[y]?"<sup>注</sup>":""}</button>`
}
$("main").addEventListener("click",e=>{const t=e.target.closest("button[data-iso]");if(t)proof(t.dataset.key,t.dataset.iso,+t.dataset.y)});
function updateSelection(){
 $("chosen").innerHTML=chosen.map((i,j)=>`<button data-id="${i}" aria-label="移除${esc(ent[i][0])}" ${chosen.length===1?"disabled":""}><i style="background:${palette[j]}"></i>${esc(ent[i][0])}<span>×</span></button>`).join("");
 $("compareSearchInput").disabled=chosen.length>=8;
 $("selectionNote").textContent=chosen.length===8?"已选 8 个，移除一个后可继续添加。":"已选 "+chosen.length+" 个";
 const selected=$("auditId").value;
 selectMenu($("auditId"),chosen.map(i=>[i,ent[i][0]]),chosen.includes(selected)?selected:chosen[0]);
 $("preset").value=presets.find(([n,s])=>s===chosen.join(" "))?.[1]||"";
 comparison();showScores()
}
function trendChart(){
 const m=metrics[measure],rebased=$("rebased").checked;
 const data=chosen.map((i,n)=>{
  const a=obs[i]?.[measure]||{},initial=a[2021];
  return {id:i,color:palette[n],values:years.map(y=>[y,rebased?(a[y]!=null&&initial>0?a[y]*100/initial:null):a[y]])}
 });
 const vec=data.flatMap(s=>s.values.map(t=>t[1])).filter(Number.isFinite);
 $("legend").innerHTML=data.map(s=>`<span><i style="background:${s.color}"></i>${esc(ent[s.id][0])}${s.values.some(t=>Number.isFinite(t[1]))?"":"（无值）"}</span>`).join("");
 if(!vec.length){$("lines").innerHTML='<p class="empty">这一组没有可画的序列。指数化时需要大于零的 2021 年基数。</p>';return}
 const slim=innerWidth<540,width=slim?382:565,height=244,left=slim?72:83,right=width-24;
 const x=d3.scalePoint().domain(years).range([left,right]);
 let max=Math.max(...vec),min=Math.min(...vec);
 if(max===min){max+=1;min-=1}
 const y=d3.scaleLinear().domain([min,max]).nice(4).range([height-32,19]);
 const path=d3.line().defined(v=>Number.isFinite(v[1])).x(v=>x(v[0])).y(v=>y(v[1]));
 let svg=`<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(m.label)}，${rebased?"2021 年等于 100 的指数":"年度数值"}，原始数据见下方表格">`;
 for(const n of y.ticks(4))svg+=`<line x1="${left}" y1="${y(n)}" x2="${right}" y2="${y(n)}" stroke="#d6e0dc"/><text x="${left-8}" y="${y(n)+4}" text-anchor="end">${compact(n,2)}</text>`;
 for(const t of years)svg+=`<text x="${x(t)}" y="${height-6}" text-anchor="middle">${t}</text>`;
 svg+=`<line x1="${x(year)}" y1="10" x2="${x(year)}" y2="${height-22}" stroke="#89a79b" stroke-dasharray="4 4"/>`;
 for(const s of data){
  svg+=`<path d="${path(s.values)||""}" stroke="${s.color}" stroke-width="2.6" stroke-linejoin="round" fill="none"/>`;
  for(const [a,b] of s.values)if(Number.isFinite(b))svg+=`<circle cx="${x(a)}" cy="${y(b)}" r="${a===year?5.8:4.1}" fill="${s.color}" stroke="#fff" stroke-width="1.2"><title>${esc(ent[s.id][0])} ${a}　${fmt(b)}</title></circle>`
 }
 $("lines").innerHTML=svg+"</svg>"
}
function comparison(){
 const m=metrics[measure];$("compareMetric").value=measure;$("year").value=year;
 $("seriesLabel").textContent=m.label;
 $("barLabel").textContent="同年比较　·　"+m.unit;
 const nums=chosen.map(i=>obs[i]?.[measure]?.[year]).filter(Number.isFinite);
 const lo=Math.min(0,...nums),hi=Math.max(0,...nums),span=hi-lo||1;
 $("bars").innerHTML=chosen.map((i,j)=>{
  const n=obs[i]?.[measure]?.[year];
  const left=(Math.min(n||0,0)-lo)*100/span,size=Math.abs(n||0)*100/span;
  return `<div class="compare-bar"><span>${esc(ent[i][0])}</span><div><i style="left:${left}%;width:${size}%;background:${palette[j]}"></i><i style="left:${-lo*100/span}%;border-left:1px solid #6b8c8a"></i></div><b title="${fmt(n,8)}">${n==null?"缺测":compact(n,3)}</b></div>`
 }).join("");
 $("barNote").textContent=`${year} 年有值 ${nums.length} / ${chosen.length} 个。条形以零为基准，显示原单位。`;
 $("comparison").innerHTML=makeTable(["国家或地区",...years,"2021–25 变化"],chosen.map(i=>{
  let a=obs[i]?.[measure]||{};
  return `<tr>${firstColumn(i)}${years.map(y=>`<td class="${year===y?"here":""}">${valueButton(i,measure,y)}</td>`).join("")}<td>${esc(deltaText(a[2021],a[2025],m.unit))}</td></tr>`
 }));
 $("comparisonNote").textContent=`${m.source}　·　${measure}　·　${m.unit}　·　${m.release}。表格始终使用原始值。占比的变化按百分点表示，正基数且末值非负时计算相对变化，其余显示原单位差。折线遇缺测断开，指数化要求 2021 年为正。`;
 all("#quickMetrics button").forEach(b=>b.setAttribute("aria-pressed",measure===b.dataset.m));
 trendChart()
}
function changeSeries(k){
 measure=k;if(!metrics[k].counts[year])year=+Object.keys(metrics[k].counts).at(-1);
 $("rebased").checked=false;comparison()
}
$("chosen").onclick=e=>{const b=e.target.closest("button");if(b&&chosen.length>1){chosen=chosen.filter(k=>k!==b.dataset.id);updateSelection()}};
suggest("compareSearch",i=>{if(!chosen.includes(i)&&chosen.length<8){chosen.push(i);updateSelection()}},{label:"添加国家或地区",list:()=>favorites.filter(k=>!chosen.includes(k))});
selectMenu($("preset"),[["","选择一组国家"],...presets.map(([a,b])=>[b,a])],"");
$("preset").onchange=e=>{if(e.target.value){chosen=clean(e.target.value);updateSelection()}};
$("reset").onclick=()=>{chosen=clean(presets[0][1]);updateSelection()};
$("compareMetric").innerHTML=metricOptions(measure);
$("compareMetric").onchange=e=>changeSeries(e.target.value);$("changeMetric").onclick=()=>pickMetric(measure,changeSeries);
$("quickMetrics").innerHTML=["SP.POP.TOTL","IS.RRS.TOTL.KM","ITF.INFRASTRUCTURE.KM.ROAD.ROAD","IS.SHP.GOOD.TU","IS.AIR.PSGR","NY.GDP.PCAP.KD","NV.IND.MANF.ZS","IT.NET.USER.ZS"].filter(k=>metrics[k]).map(k=>`<button data-m="${k}" class="btn">${esc(metrics[k].label)}</button>`).join("");
$("quickMetrics").onclick=e=>{const b=e.target.closest("button");if(b)changeSeries(b.dataset.m)};
$("definition").onclick=()=>proof(measure);
selectMenu($("year"),years.map(y=>[y,y]),year);$("year").onchange=e=>{year=+e.target.value;comparison()};
$("rebased").onchange=trendChart;
$("exportCompare").onclick=()=>{
 const m=metrics[measure];
 saveCsv("compare-"+measure+".csv",["实体","中文","口径","代码","指标","单位","年份","数值","2021=100","脚注","发布日期或取数日","来源","机构","许可"],chosen.flatMap(i=>years.map(y=>{
  const a=obs[i]?.[measure]||{};return [i,ent[i][0],m.source,measure,m.label,m.unit,y,a[y],a[y]!=null&&a[2021]>0?a[y]*100/a[2021]:null,flags[i]?.[measure]?.[y],m.release,m.url,m.provider,m.terms]
 })))
};

function scaled(d,v){
 if(!Number.isFinite(v))return null;
 const step=Math.min(100,Math.max(0,100*(v-d.low)/(d.high-d.low)));
 return d.scale==="inverse"?100-step:step
}
function computeScore(id,y,m=model,w=weights){
 let observed=0,needed=0,numerator=0,available=0,total=d3.sum(w);
 const parts=m.groups.map((g,j)=>{
  const vec=g.factors.map(d=>scaled(d,obs[id]?.[d.id]?.[y])),known=vec.filter(Number.isFinite);
  if(w[j]>0){observed+=known.length;needed+=vec.length}
  numerator+=w[j]*d3.sum(known)/vec.length;available+=w[j]*known.length/vec.length;
  return vec.length===known.length?d3.mean(known):null
 });
 if(!total)return {parts,observed,needed};
 const low=numerator/total,high=observed===needed?low:Math.min(100,low+100*(total-available)/total);
 const value=observed===needed?low:null,stress=[];
 if(value!=null)parts.forEach((v,i)=>{if(w[i]>0)for(const p of [-.2,.2])stress.push((numerator+p*w[i]*v)/(total+p*w[i]))});
 return {value,observed,needed,low,high,stressLow:d3.min(stress),stressHigh:d3.max(stress),parts,share:available/total}
}
function renderFormula(){
 const total=d3.sum(weights);
 $("weightTotal").textContent=total?weights.filter(Boolean).length+" 个维度参与":"至少保留一个维度";
 weights.forEach((v,j)=>{$("out"+j).textContent=total?pct(v*100/total,1):"—"});
 $("exportScore").disabled=!total
}
function renderWeights(){
 $("modelTabs").innerHTML=MODELS.map(m=>`<button data-model="${m.id}" aria-pressed="${m.id===model.id}">${esc(m.title)}</button>`).join("");
 $("scoreSummary").textContent=model.summary;
 $("weights").innerHTML=model.groups.map((g,j)=>`<label><span>${esc(g.label)}</span><input id="factor${j}" type="range" min="0" max="10" step="1" data-j="${j}" value="${weights[j]}" aria-label="${esc(g.label)}相对权重"><output id="out${j}" for="factor${j}"></output></label>`).join("");
 $("assumptionText").innerHTML=`<p>先将每项指标换算到 0–100，再对同一维度内的指标求算术平均。维度分乘以相对权重后求和，除以权重之和。两套方案默认各维度等权，年际间使用同一换算基准。</p><p>百分比直接使用 0–100 的数值。对人均 GDP 和预期寿命，取 2021 年收录地区的第 5 和第 95 百分位为 0 和 100 分的固定参照。中间用线性插值，超出时停在相应端点。五岁以下儿童死亡率反向换算。分位点按排序后位置 p × (n − 1) 插值。</p><p>参照值来自本版可用样本，不是政策目标。选择这一基期是为了固定年际尺度，疫情等异常情况可能影响基期。就业率同时受人口结构等因素影响，各项平均会掩盖内部差异。</p>`
}
function showInputs(){
 const id=$("auditId").value;if(!id)return;
 const total=d3.sum(weights);
 $("details").innerHTML=makeTable(["维度","原始指标",scoreYear+" 年原值","单位","0–100 换算值","基准下限 / 上限","权重占比"],
 model.groups.flatMap((g,j)=>g.factors.map(d=>{
  const v=obs[id]?.[d.id]?.[scoreYear],m=metrics[d.id];
  return `<tr><th>${esc(g.label)}</th><td>${esc(m.label)}</td><td>${valueButton(id,d.id,scoreYear)}</td><td>${esc(m.unit)}</td><td>${fmt(scaled(d,v),2)}</td><td>${fmt(d.low,2)} / ${fmt(d.high,2)} ${d.scale==="inverse"?"↓":""}</td><td>${total?pct(100*weights[j]/(total*g.factors.length),2):"—"}</td></tr>`
 })))
}
function showScores(){
 renderFormula();showInputs();
 if(!d3.sum(weights)){
  $("scoreBars").innerHTML='<p class="empty">全部权重为零。请启用至少一个维度。</p>';$("scores").innerHTML=$("historicalScores").innerHTML=$("completeNote").textContent="";return
 }
 const rows=chosen.map(i=>[i,computeScore(i,scoreYear)]);
 $("scoreBars").innerHTML=rows.map(([id,a],j)=>`<div class="compare-bar"><span>${esc(ent[id][0])}</span><div><i style="left:0;width:${a.low}%;background:${palette[j]}"></i>${a.value==null?`<i class="gap" style="left:${a.low}%;width:${Math.max(0,a.high-a.low)}%"></i>`:""}</div><b>${a.value==null?fmt(a.low,1)+" – "+fmt(a.high,1):fmt(a.value,2)}</b></div>`).join("");
 const n=Object.keys(obs).filter(id=>computeScore(id,scoreYear).value!=null).length;
 $("completeNote").textContent=`${scoreYear} 年选择组中 ${rows.filter(([id,a])=>a.value!=null).length} / ${chosen.length} 个可评分，全部收录范围有 ${n} 个可评分。${!n?"该年正权重指标无完整样本，可改选 2024 年。":""}`;
 $("scores").innerHTML=makeTable(["对象","分值","有效项","权重覆盖","敏感区间",...model.groups.map((g,j)=>g.label+(weights[j]?"":"（停用）"))],rows.map(([id,a])=>
  `<tr>${firstColumn(id)}<td><b>${a.value!=null?fmt(a.value,2):"暂不评分"}</b></td><td>${a.observed}/${a.needed}</td><td>${pct(a.share*100)}</td><td>${a.value==null?"—":fmt(a.stressLow,2)+" – "+fmt(a.stressHigh,2)}</td>${a.parts.map(v=>`<td>${fmt(v,2)}</td>`).join("")}</tr>`));
 $("historicalScores").innerHTML=makeTable(["对象",...years],chosen.map(id=>`<tr>${firstColumn(id)}${years.map(y=>{const a=computeScore(id,y);return `<td title="有效输入 ${a.observed}/${a.needed}">${fmt(a.value,2)}</td>`}).join("")}</tr>`))
}
selectMenu($("scoreYear"),years.map(y=>[y,y]),scoreYear);
$("scoreYear").onchange=e=>{scoreYear=+e.target.value;showScores()};
$("auditId").onchange=showInputs;
$("modelTabs").onclick=e=>{const b=e.target.closest("button");if(b&&b.dataset.model!==model.id){model=MODELS.find(m=>m.id===b.dataset.model);weights=model.groups.map(()=>5);renderWeights();showScores()}};
$("resetWeights").onclick=()=>{weights=model.groups.map(()=>5);renderWeights();showScores()};
$("weights").oninput=e=>{if(e.target.matches("input")){weights[+e.target.dataset.j]=+e.target.value;showScores()}};
$("exportScore").onclick=()=>{
 const total=d3.sum(weights);if(!total)return;
 let rows=[];
 for(const i of chosen)for(const y of years){
  const a=computeScore(i,y);
  model.groups.forEach((g,j)=>g.factors.forEach(d=>{
   const m=metrics[d.id],v=obs[i]?.[d.id]?.[y];
   rows.push([i,ent[i][0],y,model.title,a.value,a.low,a.high,a.observed,a.needed,a.share,a.stressLow,a.stressHigh,g.label,a.parts[j],weights[j],weights[j]/total,weights[j]/total/g.factors.length,d.id,m.label,v,m.unit,d.scale,d.low,d.high,scaled(d,v),m.url,flags[i]?.[d.id]?.[y]])
  }))
 }
 saveCsv(model.id+"-audit.csv",["对象","名称","年份","方案","分值","下界","上界","有效输入","需求输入","权重覆盖比","敏感下界","敏感上界","维度","维度得分","相对权重","维度权重","最终因子权重","指标代码","指标","原值","单位","换算方法","原始下限","原始上限","换算值","来源","脚注"],rows)
};
renderWeights();updateSelection();

