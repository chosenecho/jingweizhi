"use strict";
(()=>{
 let active,auto,rows;
 const panel=$("pairPanel");
 globalThis.restorePair=p=>{
  active=p.has("pair")||(!p.has("ids")&&!p.has("joint"));
  if(active&&!p.has("pair"))p.set("pair","JPN,USA");
  auto=p.get("pairYear")==="common"||!/^\d{4}$/.test(p.get("y"));
 };
 globalThis.pairState=()=>active&&selected.length===2?{pair:selected.join(","),...(auto?{pairYear:"common"}:{})}:{};
 function record(k){
  const m=strength.metrics[k];
  const y=auto?commonStrengthYear(selected,k):yearIntent;
  const cells=selected.map(id=>{
   const years=Object.keys(obs[id]?.[k]||{}).filter(t=>strengthPoint(id,k,t)).join("、")||"无";
   const c=y?strengthObservation(id,k,y):{status:"没有共同年份"};
   return {id,years,value:c.p?.value,note:[c.status+estimateLabel(c.flag),c.reason,c.flag,y&&reviewNote(id,k,y)].filter(Boolean).join(" · ")};
  });
  const [a,b]=cells.map(c=>c.value),both=Number.isFinite(a)&&Number.isFinite(b);
  const gap=both?+(a-b).toPrecision(14):null;
  return {k,m,y,cells,gap,unit:m.unit==="%"?"个百分点":m.unit,ratio:both&&b!==0?a/b:null};
 }
 const value=v=>v==null?"—":v.toLocaleString("zh-CN",{maximumSignificantDigits:10});
 function line(r){
  const {k,m,y,cells,gap,unit,ratio}=r;
  const scale=Math.max(...cells.map(c=>Math.abs(c.value??0)))||1;
  const readings=cells.map((c,i)=>{
   const bar=c.value==null?"":`<span class="pairTrack"><i style="width:${Math.abs(c.value)*50/scale}%;${c.value<0?"right":"left"}:50%;background:${i?"#b35827":"#17675c"}"></i></span>`;
   return `<td>${y?`<button class="link" data-country="${c.id}" data-proof="${k}" data-time="${y}">${c.value==null?esc(c.note.split(" · ")[0]):value(c.value)}</button>`:"—"}${bar}
    ${gap==null?`<small>可用年份 · ${c.years}</small>`:""}${c.note!=="有值"&&y?`<small>${esc(c.note)}</small>`:""}</td>`;
  }).join("");
  return `<tr data-key="${k}"><th scope="row"><button class="link" data-proof="${k}">${esc(m.label)}</button><small>${esc(m.unit)} · ${esc(metrics[k].source)}</small></th>
   <td>${y||"无共同年份"}</td>${readings}<td>${gap==null?"不可比":value(gap)+" "+esc(unit)}</td>
   <td>${ratio==null?"—":value(ratio)+" 倍"}</td></tr>`;
 }
 function table(list){
  return `<div class="table" tabindex="0"><table><thead><tr><th>指标与单位</th><th>年份</th>${selected.map(id=>`<th>${esc(ent[id][0])}</th>`).join("")}<th>左减右</th><th>左除以右</th></tr></thead><tbody>${list.map(line).join("")}</tbody></table></div>`;
 }
 function exportRows(){
  saveCsv("pair-"+selected.join("-")+".csv",["领域","指标代码","指标","单位","年份","左代码","左国家","左值","左状态与脚注","左可用年份","右代码","右国家","右值","右状态与脚注","右可用年份","差距（左减右）","差距单位","倍数（左除以右）","来源","机构","版本或发布日期","原文","许可","许可链接"],
   rows.map(({k,m,y,cells,gap,unit,ratio})=>{
    const s=metrics[k];
    return [strength.domains[m.domain],k,m.label,m.unit,y,...cells.flatMap(c=>[c.id,ent[c.id][0],c.value,c.note,c.years]),gap,unit,ratio,s.source,s.provider,s.release,s.url,s.terms,s.terms_url];
   }));
 }
 globalThis.renderPair=()=>{
  panel.hidden=!active||selected.length!==2;
  $("pairOpen").hidden=!panel.hidden;
  if(panel.hidden)return;
  const [a,b]=selected;
  for(const [name,id,other] of [["pairLeft",a,b],["pairRight",b,a]]){
   $(name).innerHTML=opt([...strength.countries,...selected.filter(i=>!strength.countries.includes(i))].filter(i=>i!==other).sort(byName).map(i=>[i,ent[i][0]+" · "+i]),id);
  }
  $("pairYear").innerHTML=opt([["common","逐项最近共同年"],...[...new Set([...years,...(yearIntent?[+yearIntent]:[])])].sort((a,b)=>b-a).map(y=>[y,y+" 年"])],auto?"common":yearIntent);
  const expanded=new Set(all("#pairResults details[open]").map(d=>+d.dataset.domain));
  rows=[];
  $("pairResults").innerHTML=strength.domains.map((name,n)=>{
   const list=Object.keys(strength.metrics).filter(k=>strength.metrics[k].domain===n).map(record);
   const main=list.find(r=>r.k===key)||list.find(r=>r.k===domainPrimary[n])||list[0];
   if(!main)return `<h3>${esc(name)} · 尚无指标</h3>`;
   const more=list.filter(r=>r!==main);
   rows.push(main,...more);
   const {gap,m,unit,k,y}=main;
   const summary=gap==null?"双方缺少同年可比值":gap===0?"两国数值相同":esc(ent[a][0])+"比"+esc(ent[b][0])+(gap>0?"高":"低")+value(Math.abs(gap))+" "+esc(unit);
   const context={m:k,...(y?{y}:{})};
   return `<article><h3>${esc(name)}</h3><p>${esc(m.label)} · ${summary}　<a href="${esc(route("profile",{id:a,...context}))}#domain-${n}">${esc(ent[a][0])}档案</a>　<a href="${esc(route("rankings",{focus:a,...context,ids:selected.join(",")}))}">排名</a></p>
    ${table([main])}${more.length?`<details data-domain="${n}" ${expanded.has(n)?"open":""}><summary>展开${esc(name)}其余 ${more.length} 项</summary>${table(more)}</details>`:""}</article>`;
  }).join("");
  $("pairStatus").textContent=`${auto?"逐项取最近共同年份":yearIntent+" 年，不跨年补值"} · 共 ${rows.length} 项，${rows.filter(r=>r.gap!=null).length} 项可比。点击指标或数值查看依据。条形以中线为零，右侧为正。右值为零时不计算倍数。`;
 };
 function apply(ids){
  active=true;selected=ids;fromLatest=false;
  if(auto&&known(strength.metrics,key))yearIntent=String(commonStrengthYear(selected,key)??"");
  render();
 }
 $("pairOpen").onclick=()=>{auto=!yearIntent;apply([selected[0],selected[1]||(selected[0]==="USA"?"JPN":"USA")]);panel.scrollIntoView()};
 $("pairLeft").onchange=e=>apply([e.target.value,selected[1]]);
 $("pairRight").onchange=e=>apply([selected[0],e.target.value]);
 $("pairSwap").onclick=()=>apply([...selected].reverse());
 $("pairYear").onchange=e=>{
  auto=e.target.value==="common";
  if(!auto)yearIntent=e.target.value;
  apply(selected);
 };
 $("year").addEventListener("change",e=>{auto=!e.target.value});
 $("pairResults").onclick=e=>{
  const b=e.target.closest("[data-proof]");
  if(b)proof(b.dataset.proof,b.dataset.country,+b.dataset.time||undefined);
 };
 $("pairExport").onclick=exportRows;
})();
