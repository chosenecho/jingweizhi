"use strict";
const manufactures=PRODUCTION.industry,food=PRODUCTION.balance;
const factoryFields={establishments:["事业所数","处"],employees:["从业者","人"],shipments:["出货额等","百万日元"],value_added:["增加值","百万日元"],payroll:["人力及派遣费","百万日元"],inputs:["原料、燃料和电力等使用额","百万日元"]};
const foodFields={output_kt:["国内生产","千吨"],imports_kt:["进口","千吨"],exports_kt:["出口","千吨"],stock_delta_kt:["库存增减","千吨"],domestic_kt:["国内消费去向","千吨"],net_kg:["人均净供应","千克/人年"],kcal:["供给热量","千卡/人日"],protein_g:["供给蛋白质","克/人日"],fat_g:["供给脂肪","克/人日"]};
selectMenu($("sector"),manufactures.filter(r=>r.source==="mfg25-3.xlsx"&&r.account_year===2024).map(r=>[r.code,r.name]),"0000");
selectMenu($("industryMetric"),Object.entries(factoryFields).map(([k,v])=>[k,v[0]]),"shipments");
selectMenu($("commodity"),food.filter(r=>r.year===2025).map(r=>[r.commodity,r.commodity]),"大米");
function tableSmall(rows){
 return `<div class="table" tabindex="0"><table><thead><tr>${rows[0].map(t=>`<th>${esc(t)}</th>`).join("")}</tr></thead><tbody>${rows.slice(1).map(r=>`<tr>${r.map(x=>`<td>${esc(fmt(x,3))}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
}
function industry(){
 const group=manufactures.filter(r=>r.code===$("sector").value),main=group.filter(r=>r.source==="mfg25-3.xlsx"),alt=group.find(r=>r.source==="mfg24-1.xlsx"),old=group.find(r=>r.source==="y7309030.xlsx");
 const k=$("industryMetric").value,[title,unit]=factoryFields[k],moment=["establishments","employees"].includes(k);
 const time=moment?"establishment_year":"account_year",end=main.at(-1),t=alt[time];
 $("industryChart").innerHTML=`<p class="note">${esc(end.local)}　·　${moment?"6 月 1 日":"自然年"}　·　${unit}</p>`+chart(years.map(y=>[y,main.find(r=>r[time]===y)?.[k]]),{unit,desc:title,precision:1,width:506,height:185,bar:main.some(r=>r[k]<0)});
 $("industryText").innerHTML=`<p>${end[time]} 年的${title}为 <b>${fmt(end[k])} ${unit}</b>。为区分名录更新对比较的影响，${t} 年的原表值和参考重算值分开列出。</p>`+tableSmall([["口径",t+" 年",end[time]+" 年"],["公布时序",main.at(-2)[k],end[k]],["重算参考",alt[k],null]])+`<p class="note" style="margin-top:11px">${old[k]!=null?`旧普查的 ${old[time]} 年数值为 ${fmt(old[k])} ${unit}，仅含 4 人以上且非个人经营的事业所。`:""}2025 年调查的金额是 2024 年实绩。29 人及以下事业所采用粗增加值。${main.some(r=>r[k]<0)?"原表的负增加值按原数保留。":""}</p>`;
 $("factoryRefs").onclick=()=>overlay("制造业调查的时点与名录",`<p>2025 年调查采用了基于 2024 年经济普查基础调查更新的统计单位名录。该版时序沿用旧版的前期结果，另有一个用新名录重算的上一期参考表。请结合下表两类日期核对。</p>`+
 tableSmall([["调查年","会计年","版本","字段原表"],...group.map(r=>[r.establishment_year,r.account_year,r.kind,r.locator])])+[...new Set(group.map(t=>t.source))].map(k=>sourceItem(JP.sources[k])).join(""))
}
function chooseFood(){
 const key=$("commodity").value,previous=$("foodMetric").value;
 selectMenu($("foodMetric"),Object.entries(foodFields).filter(([k])=>food.some(r=>r.commodity===key&&r[k]!=null)).map(([k,a])=>[k,a[0]]),key==="合计"?"kcal":previous||"imports_kt");foodPlot()
}
function foodPlot(){
 const key=$("commodity").value,k=$("foodMetric").value,[title,unit]=foodFields[k],list=food.filter(r=>r.commodity===key),end=list.at(-1);
 $("foodChart").innerHTML=`<p class="note">${esc(end.local)}　·　日本财年　·　${unit}</p>`+chart(list.map(r=>[r.year,r[k]]),{unit,desc:key+title,precision:1,width:506,height:185,bar:k==="stock_delta_kt"});
 let summary=`<p>2025 财年${esc(key)}的${title}为 <b>${fmt(end[k])} ${unit}</b>。${key==="合计"?"供应量包含损耗等影响，不能视为膳食调查中的实际摄入量。":"表内数量按千吨计。"} </p>`;
 if(key==="合计")summary+=tableSmall([["年度","千卡/人日","蛋白质 g/人日","脂肪 g/人日"],...list.map(r=>[r.year,r.kcal,r.protein_g,r.fat_g])]);
 else summary+=tableSmall([["财年","生产","进口","出口","库存变化","国内消费"],...list.map(r=>[r.year,r.output_kt,r.imports_kt,r.exports_kt,r.stock_delta_kt,r.domestic_kt])]);
 $("foodText").innerHTML=summary+`<p class="note" style="margin-top:11px">2021–2024 财年为确定值，2025 财年为概算。${["大米","谷物"].includes(key)?`2025 年度表另列政府出售的饲料用米 ${fmt(end.balance_gap_kt)} 千吨。谷物包含大米，两处脚注不能重复计入。`:"分类有上下级关系，请勿将全部品目直接相加。"}</p>`;
 $("foodRefs").onclick=()=>overlay(key+" · 食料需给表",`<p>国内生产加进口，扣除出口与库存增加量，再减国内消费去向，得到正文差额。库存下降时变化值为负。谷物和大米在 2024 与 2025 年另列政府售出的饲料用米，早三年只呈现按正文计算的差额。乳制品另列的饲料用进口不并入正文。</p>`+tableSmall([["财年","口径","正文差额 千吨","原表行"],...list.map(r=>[r.year,r.status,r.balance_gap_kt,r.row])])+[...new Set(list.map(t=>t.source))].map(k=>sourceItem(JP.sources[k])).join(""))
}
$("sector").onchange=$("industryMetric").onchange=industry;
$("commodity").onchange=chooseFood;$("foodMetric").onchange=foodPlot;
industry();chooseFood();

