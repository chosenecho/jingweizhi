"use strict";
function historyKind(label) {
 if(/增速|增长率/.test(label))return "增速";
 if(/占|覆盖率|接入率|使用率|普及率/.test(label))return "占比";
 if(/人均|每百|每千|每万|每公顷|密度|单产|比率|指数|强度|生产率/.test(label))return "其他";
 return "规模";
}

function historySeries(id,key,dates) {
 const cells=dates.map(year=>{
  const entry=strengthObservation(id,key,year);
  const note=entry.flag||"";
  return {...entry,year,note,breakBefore:/断点|口径变|统计定义变|break in|series break|methodology change|change in (definition|method)/i.test(note)};
 });
 return {id,cells};
}

function historyPlot(series,dates,m) {
 const allValues=series.flatMap(s=>s.cells.filter(c=>c.p).map(c=>c.p.value));
 if(!allValues.length)return '<p class="trend-empty">所选时期没有可用观测。</p>';
 const low=Math.min(...allValues),high=Math.max(...allValues);
 // Keep tiny differences in context. Do not zoom a nearly flat series to full height.
 const pad=Math.max((high-low)*.1,Math.max(Math.abs(low),Math.abs(high))*.01)||1;
 const floor=low-pad,ceiling=high+pad;
 const x=i=>dates.length===1?248:90+320*i/(dates.length-1);
 const y=v=>174-146*(v-floor)/(ceiling-floor);
 let svg=`<svg viewBox="0 0 440 216" class="chart" role="img" aria-label="${esc(m.label)}，${dates[0]} 至 ${dates.at(-1)} 年，原值见历年表">`;
 for(const tick of new Set([floor,(low+high)/2,ceiling])){
  svg+=`<line x1="84" x2="426" y1="${y(tick)}" y2="${y(tick)}"/><text x="79" y="${y(tick)+4}" text-anchor="end">${plotNumber(tick,3)}</text>`;
 }
 dates.forEach((year,i)=>{
  if(i===dates.length-1||i%Math.ceil(dates.length/6)===0)svg+=`<text x="${x(i)}" y="205" text-anchor="middle">${year}</text>`;
 });
 series.forEach(({id,cells},index)=>{
  let path="",dots="",draw=false;
  cells.forEach((cell,i)=>{
   if(!cell.p){draw=false;return}
   const v=cell.p.value;
   path+=(draw&&!cell.breakBefore?"L":"M")+x(i)+","+y(v);
   dots+=`<circle cx="${x(i)}" cy="${y(v)}" r="5"><title>${esc(ent[id][0])} · ${cell.year} · ${v} ${esc(m.unit)}</title></circle>`;
   draw=true;
  });
  svg+=`<g class="line-${index}"><path fill="none" stroke-width="2.5" d="${path}"/>${dots}</g>`;
 });
 return svg+"</svg>";
}

function historyDescription({id,cells},unit){
 const valid=cells.filter(c=>c.p);
 const label=esc(ent[id][0]);
 if(!valid.length)return label+" · 无可用观测";
 const start=valid[0],end=valid.at(-1);
 if(valid.length===1)return `${label} · 仅 ${start.year} 年有值`;
 const breaks=cells.filter(c=>c.breakBefore).map(c=>c.year);
 if(breaks.length)return `${label} · ${breaks.join("、")} 年存在口径变化，未跨断点计算。`;
 const delta=end.p.value-start.p.value;
 let precision=2;
 while(delta&&precision<7&&Number(delta.toFixed(precision))===0)precision++;
 const change=signed(delta,unit==="%"?" 个百分点":" "+esc(unit),precision);
 return `${label} · ${start.year}–${end.year} 起止变化 ${change}${valid.length<cells.length?" · 缺失年度留空，折线断开":""}`;
}

function historyTable(series,dates,m) {
 const headings=series.map(s=>`<th>${esc(ent[s.id][0])}</th>`).join("");
 const rows=dates.map((year,i)=>`<tr><th scope="row">${year}</th>${series.map(({id,cells})=>{
  const cell=cells[i];
  const detail=cell.note||cell.reason?`<details><summary>${cell.breakBefore?"口径变化":"脚注"}</summary>${esc([cell.reason,cell.note].filter(Boolean).join(" · "))}</details>`:"";
  const value=cell.p?`<button class="link" data-code="${id}" data-date="${year}">${cell.p.value}${estimateLabel(cell.note)}</button>`:esc(cell.status);
  return `<td>${value}${detail}</td>`;
 }).join("")}</tr>`).join("");
 return `<table><caption>${esc(m.label)} · ${esc(m.unit)} · 点击数值查看来源</caption><thead><tr><th>年度</th>${headings}</tr></thead><tbody>${rows}</tbody></table>`;
}

function bindProfileHistory(root,id) {
 const range=Array.from({length:years.at(-1)-years[0]+1},(_,i)=>years[0]+i);
 const yearOptions=range.map(y=>[y,y]);
 const countries=[["","不叠加"],...ids.filter(code=>code!==id).map(code=>[code,ent[code][0]+" · "+code])];
 root.querySelectorAll(".domain-trend").forEach((box,n)=>{
  const options=Object.entries(strength.metrics).filter(([,m])=>m.domain===n);
  const metricGroups=["规模","占比","增速","其他"].map(kind=>{
   const items=options.filter(([,m])=>historyKind(m.label)===kind);
   return items.length?`<optgroup label="${kind}">${opt(items.map(([k,m])=>[k,kind+" · "+m.label]),box.dataset.key)}</optgroup>`:"";
  }).join("");
  box.innerHTML=`<figcaption>年度变化</figcaption><div class="history-controls">
   <label>指标<select name="measure">${metricGroups}</select></label>
   <label>起始年<select name="start">${opt(yearOptions,range[0])}</select></label>
   <label>结束年<select name="end">${opt(yearOptions,range.at(-1))}</select></label>
   <label>参照国<select name="peer">${opt(countries,"")}</select></label>
   </div><div class="history-output" aria-live="polite"></div>
   <details class="history-data"><summary>历年原值与脚注</summary><div></div></details>`;
  const [measure,start,end,peer]=box.querySelectorAll("select");
  const output=box.querySelector(".history-output"),table=box.querySelector(".history-data div");
  const saved=history.state?.profiles?.[n];
  if(saved&&saved.country===id){
   for(const select of [measure,start,end,peer]){
    if([...select.options].some(o=>o.value===saved[select.name]))select.value=saved[select.name];
   }
  }
  function draw(){
   const key=measure.value,m=strength.metrics[key];
   const dates=range.filter(y=>y>=+start.value&&y<=+end.value);
   const series=[id,peer.value].filter(Boolean).map(code=>historySeries(code,key,dates));
   const legend=series.map((s,i)=>`<p class="line-${i}">${historyDescription(s,m.unit)}</p>`).join("");
   const note=strengthMode()==="latest"?"":`所选年 ${strengthMode()}，历史区间可独立调整。`;
   output.innerHTML=`<p class="note">${esc(m.unit)}　${note}</p>${historyPlot(series,dates,m)}${legend}`;
   table.innerHTML=historyTable(series,dates,m);
  }
  box.onchange=e=>{
   if(+start.value>+end.value){
    if(e.target===end)start.value=end.value;else end.value=start.value;
   }
   draw();
   const state={country:id,measure:measure.value,start:start.value,end:end.value,peer:peer.value};
   history.replaceState({...history.state,profiles:{...history.state?.profiles,[n]:state}},"","#domain-"+n);
  };
  table.onclick=e=>{
   const button=e.target.closest("[data-code]");
   if(button)proof(measure.value,button.dataset.code,+button.dataset.date);
  };
  draw();
 });
 root.addEventListener("click",event=>{
  const link=event.target.closest("a[href]"),article=link?.closest(".strength-domain");
  if(article&&!link.hash&&!event.defaultPrevented)history.replaceState(history.state,"","#"+article.id);
 });
}
