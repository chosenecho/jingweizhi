"use strict";
const cohort=(()=>{
 const panel=$("cohortPanel"),start=$("cohortStart"),end=$("cohortEnd"),focus=$("cohortFocus");
 const enable=$("cohortEnable"),download=$("cohortExport");
 const countries=[...strength.countries].sort();
 const choices=[2021,2022,2023,2024,2025].map(y=>[y,y+" 年"]);
 const uis="UIS.EXPGDP.TOT";
 const rules=[
  ["coverage","覆盖不足","Under Coverage / "],
  ["break","序列中断","Change / Break in series: "],
  ["provisional","暂定数据","Provisional data / "]
 ];
 function selectedRules(value){
  return rules.filter(([id])=>value.split(",").includes(id));
 }
 function validDrop(value,keys){
  return typeof value==="string"&&!!value&&keys.includes(uis)&&
   selectedRules(value).map(([id])=>id).join(",")===value;
 }
 const describeDrop=value=>selectedRules(value).map(([,label])=>label).join("、");
 const boxes=rules.map(([id,label])=>{
  const input=document.createElement("input"),node=document.createElement("label");
  input.type="checkbox";input.value=id;
  node.append(input,label);$("uisChoices").append(node);
  return input;
 });
 let first,last,metric,enabled,notice,drop;
 $("uisChoices").onchange=()=>{
  drop=boxes.filter(b=>b.checked).map(b=>b.value).join(",");
  change();
 };
 function reset(){
  first=2021;last=2024;metric="";enabled=false;notice="";drop="";
 }
 reset();
 function restore(p){
  reset();
  if(!p.has("panel")&&!p.has("focus")&&!p.has("uisDrop"))return;
  const match=/^(202[1-5])-(202[1-5])$/.exec(p.get("panel")||"");
  if(!match||match[1]>=match[2]||p.getAll("panel").length!==1||p.getAll("focus").length>1||
     (p.has("focus")&&!p.get("focus"))){
   notice="跨年参数无效，已恢复默认预览。";return;
  }
  first=+match[1];last=+match[2];metric=p.get("focus")||"";enabled=true;
  if(p.has("uisDrop")){
   if(p.getAll("uisDrop").length===1&&validDrop(p.get("uisDrop"),[uis]))drop=p.get("uisDrop");
   else notice="UIS 脚注条件无效，未执行筛选。";
  }
 }
 function params(){
  return enabled&&metric?{panel:first+"-"+last,focus:metric,...(drop?{uisDrop:drop}:{})}:{};
 }
 function change(){
  notice="";enabled=true;render();
 }
 start.onchange=()=>{first=+start.value;last=Math.max(first+1,last);change()};
 end.onchange=()=>{last=+end.value;first=Math.min(first,last-1);change()};
 focus.onchange=()=>{metric=focus.value;change()};
 enable.onclick=()=>{
  if(enabled){reset();render()}else change();
 };
 function calculate(keys){
  const periods=[];
  for(let year=first;year<=last;year++){
   const rows=countries.map((id,i)=>{
    const cells=keys.map(k=>strengthObservation(id,k,year));
    const available=cells.every(c=>Number.isFinite(c.p?.value));
    const reasons=cells.flatMap((c,j)=>Number.isFinite(c.p?.value)?[]:
     [[keys[j],strength.metrics[keys[j]].label,c.status,c.reason].filter(Boolean).join(" · ")]);
    const previous=periods.at(-1)?.rows[i];
    let movement="首年无比较",cause="";
    if(previous){
     movement="不变";
     if(available!==previous.available){
      movement=available?"新增":"退出";
      cause=(available?year-1:year)+" 年 · "+(available?previous.reasons:reasons).join("；");
     }
    }
    return {id,cells,available,reasons,movement,cause};
   });
   periods.push({year,rows,usable:rows.filter(r=>r.available),
    added:rows.filter(r=>r.movement==="新增"),lost:rows.filter(r=>r.movement==="退出")});
  }
  const fixed=new Set(countries.filter((id,i)=>periods.every(p=>p.rows[i].available)));
  return {periods,fixed};
 }
 function mean(rows,index){
  if(!rows.length)return null;
  const values=rows.map(row=>row.cells[index].p.value);
  // Scale before summation to keep the mean finite even for very large observations.
  const scale=Math.max(...values.map(Math.abs));
  if(!scale)return 0;
  return values.reduce((sum,v)=>sum+v/scale,0)/rows.length*scale;
 }
 function averageCell(group,index,label){
  const value=mean(group,index);
  const display=value===null?"—":value!==0&&Math.abs(value)<1e-8?value.toExponential(4):fmt(value,10);
  return `<td data-label="${label}" data-value="${value??""}">${display}</td>`;
 }
 // Screen the entire window once. Annual membership, raw observations and the original group stay intact.
 function review(keys,periods,fixed,index){
  const column=keys.indexOf(uis),removed=new Map(),kept=new Set(fixed);
  $("uisReview").hidden=column<0;
  $("uisRemoved").replaceChildren();
  $("uisDetails").hidden=true;
  $("uisSummary").textContent="";
  if(column<0&&drop){drop="";notice="组合已不含 UIS 研发指标，已移除脚注筛选。"}
  for(const box of boxes)box.checked=drop.split(",").includes(box.value);
  if(!drop)return null;
  const filters=selectedRules(drop);
  for(const {year,rows} of periods){
   for(const {id,cells} of rows){
    if(!fixed.has(id))continue;
    for(const note of (cells[column].flag||"").split(" · ")){
     const rule=filters.find(([,,prefix])=>note.startsWith(prefix));
     if(!rule)continue;
     kept.delete(id);
     if(!removed.has(id))removed.set(id,[]);
     removed.get(id).push(year+" 年 · "+rule[1]+" · "+note);
    }
   }
  }
  $("uisDetails").hidden=!removed.size;
  $("uisRemoved").innerHTML=[...removed].map(([id,reasons])=>
   `<li><strong>${country(id)}</strong><ul>${reasons.map(r=>"<li>"+esc(r)+"</li>").join("")}</ul></li>`).join("");
  let msg=`固定组 ${fixed.size} 国，排除 ${removed.size} 国，筛选后保留 ${kept.size} 国。`;
  if(kept.size){
   const delta=group=>mean(periods.at(-1).rows.filter(r=>group.has(r.id)),index)-
    mean(periods.at(-2).rows.filter(r=>group.has(r.id)),index);
   const a=delta(fixed),b=delta(kept),unit=strength.metrics[metric].unit;
   const show=v=>(v>0?"+":"")+fmt(v,10);
   msg+=` ${last-1} 至 ${last} 年，${strength.metrics[metric].label}均值变化（${unit==="%"?"百分点":unit}）为原组 ${show(a)}，筛选后 ${show(b)}。`;
   if(Math.sign(a)*Math.sign(b)<0)msg+="变化方向相反，请核对样本构成。";
  }else msg+="筛选后无可用国家，无法比较均值。";
  $("uisSummary").textContent=msg;
  return {kept,removed};
 }
 function table(periods,fixed,index,screen){
  const m=strength.metrics[metric];
  const labels=["年份","当年可用数","全期固定数","当年可用组均值","全期固定组均值","新增","退出"];
  if(screen)labels.splice(5,0,"筛选后固定组均值");
  const body=periods.map((p,i)=>{
   const stable=p.rows.filter(r=>fixed.has(r.id));
   return `<tr data-year="${p.year}"><th scope="row">${p.year}</th>
    <td data-label="当年可用数">${p.usable.length}</td><td data-label="全期固定数">${fixed.size}</td>
    ${averageCell(p.usable,index,labels[3])}${averageCell(stable,index,labels[4])}
    ${screen?averageCell(stable.filter(r=>screen.kept.has(r.id)),index,labels[5]):""}
    <td data-label="新增">${i?p.added.length:"—"}</td><td data-label="退出">${i?p.lost.length:"—"}</td></tr>`;
  });
  $("cohortTable").innerHTML=`<table><caption>${esc(m.label)} · ${esc(m.unit)} · 各组简单均值</caption>
   <thead><tr>${labels.map(label=>`<th scope="col">${label}</th>`).join("")}</tr></thead>
   <tbody>${body.join("")}</tbody></table>`;
 }
 const country=id=>esc(ent[id][0])+"（"+esc(id)+"）";
 function movements(title,rows){
  if(!rows.length)return `<p>${title} 0 国</p>`;
  return `<h4>${title} ${rows.length} 国</h4><ul>${rows.map(r=>
   `<li><strong>${country(r.id)}</strong> · ${esc(r.cause)}</li>`).join("")}</ul>`;
 }
 function exportPanel(keys,periods,fixed,screen){
  const header=["ISO","国家","年份","当年可用","全期固定","新增退出","变化原因","起始年","结束年","展示指标",
   ...keys.flatMap(k=>["数值","状态","排除原因","脚注","单位","来源","来源版本","来源SHA256","来源机构","许可","许可链接"].map(field=>k+"_"+field))];
  header.push(...reviewColumn(keys));
  if(screen)header.push("UIS全期排除条件","筛选后固定组","全期脚注排除原因");
  const rows=periods.flatMap(p=>p.rows.map(row=>[
   row.id,ent[row.id][0],p.year,row.available?"是":"否",fixed.has(row.id)?"是":"否",row.movement,row.cause,first,last,metric,
   ...row.cells.flatMap((cell,i)=>{
    const m=metrics[keys[i]];
    return [cell.p?.value,cell.status,cell.reason,cell.flag,strength.metrics[keys[i]].unit,m.url,m.release,m.sha,m.provider,m.terms,m.terms_url];
   }),...reviewColumn(keys,row.id,p.year),...(screen?[describeDrop(drop),screen.kept.has(row.id)?"是":"否",
    screen.removed.get(row.id)?.join("；")||(fixed.has(row.id)?"":"不属于原固定组")]:[])]));
  saveCsv("panel.csv",header,rows);
 }
 function update(keys){
  if(keys.length<2||keys.length>5||new Set(keys).size!==keys.length||keys.some(k=>!known(strength.metrics,k))){
   reset();panel.hidden=true;download.disabled=true;download.onclick=null;
   $("cohortRoster").open=false;
   for(const node of [start,end,focus,$("cohortSummary"),$("cohortTable"),$("cohortChanges"),$("cohortMembers"),$("cohortSources"),$("cohortHint")])node.replaceChildren();
   return;
  }
  if(metric&&!keys.includes(metric)){
   reset();notice="原展示指标不在当前组合中，已恢复默认预览。";
  }
  if(!enabled||!metric)metric=keys[0];
  panel.hidden=false;
  start.innerHTML=opt(choices.slice(0,-1),first);
  end.innerHTML=opt(choices.slice(1),last);
  focus.innerHTML=opt(keys.map(k=>[k,strength.metrics[k].label+"（"+strength.metrics[k].unit+"）"]),metric);
  const {periods,fixed}=calculate(keys);
  $("cohortSummary").textContent=`${first}–${last} 年 · 全期固定样本 ${fixed.size} / ${countries.length} 国 · ${keys.length} 项指标。`+
   (fixed.size?"":"所选期间没有满足全部条件的国家，可缩短期间或减少指标。");
  enable.textContent=enabled?"移除跨年条件并恢复预览":"将跨年条件加入查询";
  enable.setAttribute("aria-pressed",String(enabled));
  const legacy=keys.some(k=>!Object.hasOwn(strength.metrics[k],"excluded"));
  $("cohortHint").textContent=notice+(legacy?"此数据版本沿用旧脚注排除规则，可能误排调查名称含 Budget 的记录。":"")+
   (enabled?"已加入当前查询。请复制下方查询链接，或在个人研究工作台保存。":"当前为预览。点击加入查询或修改年份、展示指标后，再复制链接或保存研究。");
  const index=keys.indexOf(metric),screen=review(keys,periods,fixed,index);
  table(periods,fixed,index,screen);
  const notices=$("cohortNotices");
  const notes=reviewColumn(keys).length?periods.flatMap(p=>p.rows.flatMap(r=>{
   const [text]=reviewColumn(keys,r.id,p.year);
   return text?[`<li>${country(r.id)} · ${p.year}　${esc(text)}</li>`]:[];
  })):[];
  notices.hidden=!notes.length;
  notices.innerHTML=notes.length?`<summary>核查提示 · ${notes.length} 条国家年度记录，点击查看</summary><ul>${notes.join("")}</ul>`:"";
  $("cohortSources").innerHTML=keys.map(k=>`<button type="button" class="link" data-key="${esc(k)}">${esc(strength.metrics[k].label)} · 来源</button>`).join("");
  $("cohortSources").onclick=e=>{
   const button=e.target.closest("button[data-key]");
   if(button)proof(button.dataset.key);
  };
  $("cohortChanges").innerHTML=periods.map((p,i)=>i?
   `<details data-year="${p.year}"><summary>${p.year} 年 · 新增 ${p.added.length} 国，退出 ${p.lost.length} 国</summary>
   ${movements("新增",p.added)}${movements("退出",p.lost)}</details>`:
   `<p>${p.year} 年为首年，不与区间外年份比较。</p>`).join("");
  $("cohortMembers").innerHTML=fixed.size?`<ul>${[...fixed].map(id=>`<li>${country(id)}</li>`).join("")}</ul>`:"全期固定样本为空。";
  download.disabled=false;
  download.onclick=()=>exportPanel(keys,periods,fixed,screen);
 }
 return {restore,params,update,validDrop,describeDrop};
})();
