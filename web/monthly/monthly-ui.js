"use strict";
(()=>{
 const {items,sources,values}=JP_MONTH;
 const menu=$("mGroup"),metric=$("mIndicator"),year=$("mYear");
 const list=(id)=>values[id].filter(r=>r[8]===1);
 const selected=items.find(x=>x[0]===params.get("monthly"))||items.find(x=>x[0]==="e0_100")||items[0];
 const groups=[...new Set(items.map(x=>x[1]))];
 selectMenu(menu,groups.map(k=>[k,k]),selected[1]);
 function group(id){
  const options=items.filter(x=>x[1]===menu.value).map(x=>[x[0],x[2]+" · "+x[3]]);
  selectMenu(metric,options,id||options[0][0]);
  series()
 }
 function series(){
  const opts=[["","全部年份"],...[...new Set(list(metric.value).map(r=>r[0].slice(0,4)))].reverse().map(n=>[n,n+" 年"])];
  selectMenu(year,opts,year.value);render()
 }
 const relevant=()=>list(metric.value).filter(r=>r[0].startsWith(year.value));
 const meta=()=>items.find(x=>x[0]===metric.value);
 function change(row){
  if(row[3]!==null)return signed(row[3],row[4],2);
  const past=String(+row[0].slice(0,4)-1)+row[0].slice(4);
  const prior=list(metric.value).find(r=>r[0]===past);
  if(!prior||!prior[1])return "—";
  if(meta()[3]==="%")return signed(row[1]-prior[1]," 个百分点 †",2);
  return signed(diff(row[1],prior[1]),"% †",2)
 }
 function at(t){
  const r=t.split("-").map(Number);
  return r[0]*12+r[1]-1
 }
 function render(){
  const [id,category,name,unit,note]=meta(),a=relevant(),last=a.at(-1),older=values[id];
  if(!last)return;
  $("mDate").textContent=last[0]+"　/　"+category+"　·　"+last[2];
  $("mHeading").textContent=name;
  $("mValue").innerHTML=fmt(last[1],4)+"<small>"+esc(unit)+"</small>";
  $("mChange").textContent="同比 "+change(last);
  const cnt=at(last[0])-at(a[0][0])+1;
  const xs=Array.from({length:cnt},(_,i)=>{
   const t=at(a[0][0])+i,month=Math.floor(t/12)+"-"+numberTag(t%12+1);
   return [month,a.find(row=>row[0]===month)?.[1]??null]
  });
  const narrow=window.innerWidth<620;
  $("monthPlot").innerHTML=chart(xs,{width:narrow?328:548,height:narrow?167:185,labels:false,unit,desc:name});
  all("circle",$("monthPlot")).forEach((node,i)=>{
   if(a[i][2]==="快报")node.classList.add("flash");
   node.firstElementChild.textContent+="　"+a[i][2]
  });
  const xt=all("text",$("monthPlot"));
  if(narrow)xt.forEach((node,j)=>{if(j!==0&&j!==xt.length-1&&j%3!==0)node.remove()});
  $("mRange").innerHTML=esc(a[0][0])+" 至 "+esc(last[0])+"　·　"+a.length+" 个月"+(a.length<cnt?"，缺 "+(cnt-a.length)+" 个月":"")+(a.some(r=>r[2]==="快报")?'　<span class="month-key">快报</span>':"");
  $("mScope").textContent=note;
  $("mTable").innerHTML=`<table><thead><tr><th scope="col">月份</th><th scope="col">数值 · ${esc(unit)}</th><th scope="col">同比</th><th scope="col">标记</th><th scope="col">版本数</th></tr></thead><tbody>${[...a].reverse().map(row=>`<tr><th scope="row"><button class="link" data-release="${row[0]}" aria-label="查阅 ${row[0]} 的原表和版本">${row[0]}</button></th><td>${fmt(row[1],5)}</td><td>${esc(change(row))}</td><td>${esc(row[2])}</td><td>${older.filter(r=>r[0]===row[0]).length}</td></tr>`).join("")}</tbody></table>`;
  $("mTable").scrollTop=0
 }
 function versions(month){
  const [id,category,name,unit,note]=meta(),a=values[id].filter(r=>r[0]===month);
  const caveat=month==="2023-11"&&category==="国内航运"?"同一 e-Stat 条目所附 Excel 表内月份为 10 月。此处采用标为 11 月的 PDF 月报第 8 页。":month==="2024-12"&&id.startsWith("e1_1")?"2024 年 12 月公路客运表中有一行的时间编码异常。未采用该行，另核对次年 12 月刊的同月记录。":"";
  overlay(name+" · "+month,`<p>${esc(note)}</p>${caveat?`<p class="note">${esc(caveat)}</p>`:""}${a.map(([date,v,kind,rate,mode,key,sheet,cell,primary,scale])=>{
   const [title,published,url,catalog,sha]=sources[key];
   return `<article><h3>${primary?"当前采用":"对照版本"}　${fmt(v,8)} ${esc(unit)}</h3><p><span class="pill">${esc(kind)}</span>　${esc(published)} 发布或更新${rate!=null?"　原表同比 "+esc(signed(rate,mode,5)):""}</p><p>${esc(sheet)}　·　${esc(cell)}${scale===1000?`<br>原表 ${fmt(v/scale,8)} 百万${unit==="千人公里"?"人":"吨"}公里，乘以 1,000 转为${esc(unit)}。`:""}</p><p>国土交通省　${link(url,title)}<br>${link(catalog,"原始目录")}</p><details><summary>原件 SHA-256</summary><code>${esc(sha)}</code></details></article>`
  }).join("")}`)
 }
 $("mTable").onclick=e=>{const m=e.target.closest("[data-release]")?.dataset.release;if(m)versions(m)};
 $("mExport").onclick=()=>{
  const [id,cat,name,u,note]=meta();
  saveCsv("JPN-"+id+"-"+(year.value||"all")+".csv",["分类","指标","单位","月份","数值","状态","原表同比变化","变化单位","当前采用","表名","发布或更新","文件","工作表","单元格","SHA-256","口径","原始数值","换算倍数"],values[id].filter(r=>r[0].startsWith(year.value)).map(([ym,v,kind,rate,mode,k,s,c,preferred,scale])=>{
   const [title,pub,url,,sha]=sources[k];
   return [cat,name,u,ym,v,kind,rate,mode,preferred,title,pub,url,s,c,sha,note,v/scale,scale]
  }))
 };
 menu.onchange=()=>group();metric.onchange=series;year.onchange=render;
 group(selected[0]);
 let wasNarrow=innerWidth<620;
 window.addEventListener("resize",debounce(()=>{const b=innerWidth<620;if(b!==wasNarrow){wasNarrow=b;render()}}))
})();
