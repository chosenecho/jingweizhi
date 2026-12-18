"use strict";
const joint=(()=>{
 const picker=$("jointMetric"),result=$("jointResult"),summary=$("jointSummary");
 const limit=4;
 const uis="UIS.EXPGDP.TOT";
 const years=document.createElement("div");
 years.id="jointYears";
 years.setAttribute("role","group");
 years.setAttribute("aria-label","按共同样本选择年份");
 summary.before(years);
 years.addEventListener("click",event=>{
  const button=event.target.closest("button[data-year]");
  if(!button)return;
  const year=button.dataset.year;
  chooseYear(year);
  years.querySelector('[aria-pressed="true"]')?.focus({preventScroll:true});
 });
 function showYears(keys,ids,year){
  const available=[...new Set(keys.flatMap(k=>strength.metrics[k].years))].sort((a,b)=>a-b);
  const counts=available.map(y=>{
   const present=id=>keys.every(k=>strengthPoint(id,k,y));
   return {y,selected:ids.filter(present).length,countries:strength.countries.filter(present).length};
  });
  const most=Math.max(...counts.map(c=>c.countries));
  const best=most>0?counts.filter(c=>c.countries===most).at(-1):null;
  years.hidden=false;
  years.innerHTML=counts.map(c=>`<button type="button" data-year="${c.y}" aria-pressed="${String(c.y)===year}">
   <b>${c.y}</b><span>所选 ${c.selected} / ${ids.length}</span>
   <span>国家 ${c.countries} / ${strength.countries.length}</span>
   <i aria-hidden="true" style="width:${100*c.countries/strength.countries.length}%"></i></button>`).join("");
  const hint=document.createElement("small");
  hint.textContent=best
   ?`国家共同样本最多的年份为 ${best.y} 年（${best.countries} 国，并列时取最近年份）。点击年份切换，所选对象不变。`
   :"所列年份的国家共同样本均为 0。可切换年份查看各指标的缺测情况。";
  years.append(hint);
  return counts;
 }
 let extra=[],urban={},urbanMessage="";
 picker.innerHTML='<option value="">选择附加指标</option>'+strengthOptions();
 function restore(params){
  extra=params.getAll("joint").flatMap(value=>value.split(","));
  cohort.restore(params);
  urban={};urbanMessage="";
  const groups=params.getAll("urbanGroup"),cuts=params.getAll("urbanCut");
  if(groups.length||cuts.length){
   if(groups.length===1&&cuts.length<=1){
    urban={urbanGroup:groups[0],...(cuts.length?{urbanCut:cuts[0]}:{})};
   }else urbanMessage="专题名单参数无效，未恢复筛选。";
  }
 }
 function params(){
  return extra.length?{joint:extra.join(","),...cohort.params(),...urban}:{};
 }
 function swapPrimary(previous,next){
  const index=extra.indexOf(next);
  if(index>=0&&known(strength.metrics,previous))extra[index]=previous;
 }
 function issue(k,i,keys){
  if(!known(strength.metrics,k))return "不支持的指标";
  if(keys.indexOf(k)!==i)return "重复指标";
  if(i>limit)return "超过上限";
  return "";
 }
 function update(primary,ids,year){
  const keys=[primary,...extra];
  if(urban.urbanGroup!==undefined&&!validUrbanStudy(keys,year,urban.urbanGroup,urban.urbanCut)){
   urban={};urbanMessage="专题名单参数无效，或当前年份和指标组合已变更。未附带专题名单筛选。";
  }
  const origin=urban.urbanGroup!==undefined;
  if(urbanReady){
   const link=$("jointUrbanLink");
   link.hidden=false;
   link.href=urbanHref(ids[0],year,urban.urbanGroup,urban.urbanCut);
   link.textContent=origin?"返回城市化观察 →":"打开城市化观察 →";
  }
  $("jointUrbanHint").hidden=!origin&&!urbanMessage;
  $("jointUrbanHint").textContent=origin?
   `保存研究时会附带${ent[ids[0]][0]} ${year} 年的城市化观察，名单为「${urbanGroups[urban.urbanGroup]}」，${urban.urbanCut?"按 0.01 个百分点判断持平":"按原始差值归类"}。名单筛选只用于专题，不改变下方共同样本。`:urbanMessage;
  const errors=keys.map((k,i)=>issue(k,i,keys));
  const blocked=errors.some(Boolean);
  cohort.update(blocked||!extra.length?[]:keys);
  picker.value="";
  for(const option of picker.options)option.disabled=!!option.value&&keys.includes(option.value);
  picker.disabled=blocked||extra.length>=limit;
  $("jointAdd").disabled=true;
  $("jointClear").hidden=!extra.length;
  $("jointChosen").innerHTML=extra.map((k,i)=>{
   const label=known(strength.metrics,k)?strength.metrics[k].label:k||"空指标代码";
   const error=errors[i+1];
   return `<button data-remove="${i}" aria-label="移除${esc(label)}">${error?error+" · ":""}${esc(label)} ×</button>`;
  }).join("");
  result.replaceChildren();
  years.hidden=true;
  years.replaceChildren();
  result.hidden=true;
  $("jointExport").disabled=true;
  $("jointExport").onclick=null;
  $("jointRecent").hidden=true;
  $("jointRecent").onclick=null;
  if(blocked){
   summary.textContent=errors[0]?"主指标暂不支持联合比较，请先更换主指标。":
    "无法联合比较。请移除或更正以下附加指标："+extra.flatMap((k,i)=>errors[i+1]?[errors[i+1]+"（"+(k||"空指标代码")+"）"]:[]).join("、")+"。";
   return;
  }
  if(!extra.length){
   summary.textContent="添加指标或选择示例后，可逐列核对来源并导出全部记录。";
   return;
  }
  const counts=showYears(keys,ids,year);
  const recent=counts.filter(c=>c.selected===ids.length).at(-1)?.y;
  if(recent&&String(recent)!==year){
   $("jointRecent").hidden=false;
   $("jointRecent").textContent=`改用全部指标最近共同年份（${recent} 年）`;
   $("jointRecent").onclick=()=>chooseYear(String(recent));
  }
  if(!year){
   summary.textContent="请在上方选择年份。"+(recent?"":"所选对象没有全部指标均有值的共同年份。");
   return;
  }
  const rows=ids.map(id=>{
   const cells=keys.map(k=>strengthObservation(id,k,year));
   return {id,cells,complete:cells.every(cell=>cell.p)};
  });
  const countries=strength.countries;
  const samples=keys.map(k=>new Set(countries.filter(id=>strengthPoint(id,k,year))));
  const common=counts.find(c=>String(c.y)===year)?.countries??0;
  const selectedCommon=rows.filter(r=>r.complete).length;
  summary.textContent=`${year} 年 · 所选共同样本 ${selectedCommon} / ${ids.length} · 国家总体共同样本 ${common} / ${countries.length}。各列列出单项有效样本。点击单元格查看来源，导出包含缺测与排除记录。`;
  const headings=keys.map((k,i)=>{
   const m=strength.metrics[k],count=rows.filter(r=>r.cells[i].p).length;
   return `<th scope="col">${esc(m.label)}（${esc(m.unit)}）<small>${esc(metrics[k].source)} · ${esc(k)}</small><small>所选 ${count} / ${ids.length} · 国家 ${samples[i].size} / ${countries.length}</small></th>`;
  });
  const body=rows.map(({id,cells,complete})=>{
   const values=cells.map(({p,status,reason,flag},i)=>{
    const k=keys[i],value=p?fmt(p.value,10):status;
    const note=reason?[reason,flag].filter(Boolean).join(" · "):p?.value===0?"零值":"";
    const footnote=!reason&&flag?`<details class="jointFootnote"><summary>有脚注</summary><small>${esc(flag)}</small></details>`:"";
    return `<td><button class="link" data-id="${id}" data-key="${esc(k)}" aria-label="${esc(ent[id][0])} ${esc(strength.metrics[k].label)} ${esc(value)}，查看来源">${esc(value)}</button>${note?`<small>${esc(note)}</small>`:""}${footnote}${reviewHtml(id,k,year)}</td>`;
   });
   return `<tr><th scope="row">${esc(ent[id][0])}<small>${id}</small></th>${values.join("")}<td>${complete?"是":"否"}</td></tr>`;
  });
  result.innerHTML=`<table><caption>${year} 年联合比较</caption><thead><tr><th scope="col">国家或地区</th>${headings.join("")}<th scope="col">共同样本</th></tr></thead><tbody>${body.join("")}</tbody></table>`;
  result.hidden=false;
  result.onclick=e=>{
   const button=e.target.closest("button[data-key]");
   if(!button)return;
   const {key:k,id}=button.dataset;
   // proof reads unfiltered raw values. Keep excluded observations out of the dialog.
   if(strengthExclusion(id,k,year))proof(k);
   else proof(k,id,+year);
  };
  $("jointExport").disabled=false;
  $("jointExport").onclick=()=>saveCsv("joint.csv",
   ["代码","国家","指标代码","指标","年份","单位","数值","状态","排除原因","状态与脚注","来源","来源SHA256","共同样本","来源机构","许可","许可链接",...reviewColumn(keys)],
   rows.flatMap(({id,cells,complete})=>cells.map(({p,status,reason,flag},i)=>{
    const k=keys[i],m=strength.metrics[k];
    const meta=metrics[k];
    return [id,ent[id][0],k,m.label,year,m.unit,p?.value,status,reason,flag,meta.url,meta.sha,complete?"是":"否",meta.provider,meta.terms,meta.terms_url,...reviewColumn(keys,id,year,k)];
   })));
 }
 picker.onchange=()=>{$("jointAdd").disabled=picker.disabled||!picker.value};
 $("jointAdd").onclick=()=>{
  if(!picker.value||picker.disabled||picker.selectedOptions[0].disabled)return;
  extra.push(picker.value);
  render();
 };
 $("jointChosen").onclick=e=>{
  const button=e.target.closest("button[data-remove]");
  if(!button)return;
  extra.splice(+button.dataset.remove,1);
  render();
  ($("jointChosen").querySelector("button")||picker).focus();
 };
 $("jointClear").onclick=()=>{extra=[];render()};
 function example(research){
  extra=["IT.NET.USER.ZS",research];
  chooseMetric("NY.GDP.MKTP.CD");
 }
 for(const [button,keys] of [
  ["jointUrban",urbanKeys],["jointElectric",powerKeys],
  ["jointPopulation",["SP.DYN.CBRT.IN","SP.DYN.CDRT.IN","SM.POP.TOTL.ZS","SP.POP.TOTL"]]
 ]){
  if(!keys.every(k=>known(strength.metrics,k)&&known(metrics,k)))continue;
  $(button).hidden=false;
  $(button).onclick=()=>{
   extra=keys.slice(1);
   chooseMetric(keys[0]);
  };
 }
 $("jointExample").onclick=()=>example("GB.XPD.RSDV.GD.ZS");
 if(known(strength.metrics,uis)&&known(metrics,uis)){
  $("jointUisExample").hidden=false;
  $("jointSourceNote").hidden=false;
  $("jointUisExample").onclick=()=>example(uis);
 }
 return {restore,params,swapPrimary,update};
})();
