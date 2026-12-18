"use strict";
const $ = id => document.getElementById(id);
const {names,metrics} = trial;
const keys = trial.mapKeys;
const scale="NV.IND.MANF.CD", weight="NV.IND.MANF.ZS", growth="NV.IND.MANF.KD.ZG", pop="SP.POP.TOTL";
const topics=new Map(trial.domains.map(d=>[d.id,d]));
const topicFor=k=>topics.get(metrics[k].domain);
const growthKeys=new Set([growth,"NY.GDP.MKTP.KD.ZG","SP.POP.GROW"]);
function mapLabel(k){
  if(k==="UIS.EXPPPP.CONST") return "研发总额 · 不变价 PPP";
  if(k==="UIS.EXPPPP.CUR") return "研发总额 · 当年价 PPP";
  if(k==="GB.XPD.RSDV.GD.ZS") return "研发支出占 GDP 比重 · WDI";
  if(k==="ESTAT.COFOG2") return "国防支出占 GDP 比重";
  if(k==="ESTAT.GF02.EUR") return "国防支出金额";
  return metrics[k].label;
}
const ids = Object.keys(names).sort((a,b)=>names[a].localeCompare(names[b],"zh"));
const params = new URLSearchParams(location.search);
let key = keys.includes(params.get("m")) ? params.get("m") : topics.get(params.get("domain"))?.keys[0]||pop;
let y = params.get("y") || "2024";
let left = ids.includes(params.get("a")) ? params.get("a") : "DEU";
let right = ids.includes(params.get("b")) ? params.get("b") : "JPN";
if(left===right) right=left==="JPN"?"DEU":"JPN";
let inspecting=params.get("view")==="country" && ids.includes(params.get("a"));
const colors = ["#c5e5d7","#83cbb7","#3d9f94","#126c68","#063842"];
const row = (k,id,year=y) => metrics[k].years[year]?.find(r=>r.id===id);
const omitted=(k,id)=>metrics[k].excluded?.[id]?.[y];
const noteFor=(k,id)=>metrics[k].notes?.[id]?.[y];
function status(k,id){
  if(!metrics[k].years[y])return "本年未收录";
  return omitted(k,id)?"按口径排除":row(k,id)?"有值":"缺测";
}
function comment(k,r){
  const excluded=omitted(k,r.id), note=noteFor(k,r.id);
  if(excluded)return [excluded.reason,"原值 "+excluded.value,excluded.flag].join(" · ");
  return r.flag||[note?.reading,note?.note].filter(Boolean).join(" · ");
}
function valueFor(k,id){return row(k,id)?show(k,row(k,id)):status(k,id)}
const fmt = n => n.toLocaleString("zh-CN",{maximumFractionDigits:2});
function show(k,r){
  if(!r) return "缺测";
  const v=r.value;
  if(k==="ESRI.MANF.JPY"&&Math.abs(v)>=1000)return fmt(v/1000)+" 万亿日元";
  if(k==="OECD.FBB.100HB")return "每百人 "+fmt(v)+" 份订阅";
  if(k.startsWith("UIS.EXPPPP.")&&Math.abs(v)>=1000) return fmt(v/100000)+" 亿国际元";
  if(metrics[k].unit==="2015年不变价美元"&&Math.abs(v)>=1e8) return fmt(v/1e8)+" 亿美元（2015 年价）";
  if(metrics[k].unit==="当年美元" && Math.abs(v)>=1e8) return fmt(v/1e8)+" 亿美元";
  if(metrics[k].unit==="当年国际元" && Math.abs(v)>=1e8) return fmt(v/1e8)+" 亿国际元";
  if(k===pop && Math.abs(v)>=1e8) return fmt(v/1e8)+" 亿人";
  if(k===pop && Math.abs(v)>=10000) return fmt(v/10000)+" 万人";
  if(metrics[k].unit==="当年美元") return fmt(v)+" 美元";
  if(metrics[k].unit==="吨" && Math.abs(v)>=10000) return fmt(v/10000)+" 万吨";
  if(metrics[k].unit==="TEU" && Math.abs(v)>=10000) return fmt(v/10000)+" 万 TEU";
  if(k==="ESTAT.GF02.EUR" && Math.abs(v)>=100) return fmt(v/100)+" 亿欧元";
  const n = v!==0 && Math.abs(v)<0.005 ? v.toPrecision(2) : fmt(v);
  if(k==="IT.NET.BBND.P2") return n+" 个/百人";
  if(k==="SP.POP.SCIE.RD.P6") return n+" 人/百万人";
  return n+(metrics[k].unit==="%"?"%":" "+metrics[k].unit);
}
function node(tag,text,cls){
  const el=document.createElement(tag);
  if(text!=null) el.textContent=text;
  if(cls) el.className=cls;
  return el;
}
function action(text,fn,cls){
  const b=node("button",text,cls);
  b.onclick=fn;
  return b;
}
function choose(id,side="left"){
  if(side==="left"){
    if(id===right) right=left;
    left=id;
  }else{
    if(id===left) left=right;
    right=id;
  }
  renderPair();
}
function inspect(id){
  inspecting=true;
  $("tooltip").hidden=true;
  choose(id);
  $("countryName").focus({preventScroll:true});
  const bounds=$("side").getBoundingClientRect();
  if(bounds.top<0 || bounds.bottom>innerHeight) $("side").scrollIntoView({block:"start"});
}
$("back").onclick=()=>{
  inspecting=false;
  renderPair();
  $("viewAll").focus({preventScroll:true});
  if(matchMedia("(max-width:850px)").matches) $("title").scrollIntoView();
};
$("viewAll").onclick=()=>{$("list").open=true};
function renderCountry(){
  $("ranking").hidden=inspecting;
  $("country").hidden=!inspecting;
  if(!inspecting) return;
  $("countryName").textContent=names[left];
  const reason=noteFor(key,left)?.reading;
  $("highlight").textContent=y+" 年 · "+metrics[key].label+"　"+(reason&&!row(key,left)?reason:valueFor(key,left));
  const aside=$("parallel");
  aside.replaceChildren();
  const newer=Object.keys(metrics).filter(k=>metrics[k].base && row(k,left,"2025") &&
    !row(metrics[k].base,left,"2025") && !metrics[k].excluded?.[left]?.["2025"]);
  if(newer.length){
    const panel=node("details");
    panel.open=params.get("refs")==="1";
    panel.append(node("summary","2025 年另有 "+new Set(newer.map(k=>metrics[k].base)).size+" 项可参考"));
    panel.append(node("small","原指标缺测，以下按各自来源、单位和统计范围单列。"));
    for(const k of newer){
      const r=row(k,left,"2025");
      const go=action(mapLabel(k)+"　"+show(k,r),()=>{y="2025";change(k);$("topic").scrollIntoView()});
      go.dataset.ref=k;
      panel.append(go);
    }
    aside.append(panel);
  }
  if(trial.projection){
    const v=trial.projection.values.find(r=>r[0]===left);
    if(v){
      const info=node("details"), link=node("a","OWID 原表 ↗");
      link.href=trial.projection.doc;
      info.append(node("summary","2025 人口密度预测 · "+fmt(v[2])+" 人/km²"),node("small",trial.projection.guide),link);
      if(newer.length)aside.firstChild.append(info);
      else if(y==="2025")aside.append(info);
    }
  }
  aside.hidden=!aside.childElementCount;
  $("places").hidden=!trial.spatial;
  $("places").href="spatial/index.html?id="+left;
  $("supplement").hidden=!(trial.usa && left==="USA" && key===scale);
  if(!$("supplement").hidden){
    const ref=trial.usa, link=node("a","BEA / FRED 原表 ↗");
    link.href=ref.source.doc;
    $("supplement").replaceChildren(node("b",y+" 年美国制造业增加值 "+fmt(ref.values[y])+" 百万美元（当年价）"),
      node("div",ref.guide),link);
  }
  const expanded=$("domains").querySelector("details[open]")?.dataset.domain;
  $("domains").replaceChildren();
  for(const domain of trial.domains){
    const k=domain.keys[0], m=metrics[k], r=row(k,left);
    const box=node("details");
    box.name="domain";
    box.dataset.domain=domain.id;
    box.open=expanded===domain.id;
    const title=node("summary");
    const label=node("span",domain.label);
    label.append(node("small",m.label));
    title.append(label,node("b",m.years[y]?show(k,r):"本年未收录",r?"":"muted"));
    box.append(title);
    const shown=domain.more?.includes(key)?[key,...domain.keys]:[...domain.keys];
    if(y==="2025")for(const k of domain.more||[]){
      if(metrics[k].base && row(k,left) && !shown.includes(k))shown.push(k);
    }
    for(const code of shown){
      const item=metrics[code], point=row(code,left), source=item.source;
      const detail=node("div",null,"fact");
      const value=point?point.value+" "+item.unit:status(code,left);
      const use=action(mapLabel(code)+" ↗",()=>{
        box.open=false;
        change(code);
        $("topic").scrollIntoView({block:"start"});
      });
      use.dataset.key=code;
      use.setAttribute("aria-label","在地图上查看"+item.label);
      detail.append(use,node("div",value,"exact"));
      if(item.base)detail.append(node("small",item.guide));
      const link=node("a",source.source+" · "+source.release+" ↗");
      link.href=source.doc||source.url;
      detail.append(link);
      const flag=comment(code,point||{id:left});
      if(flag){
        const note=node("details",null,"flag");
        note.append(node("summary","原表脚注与口径"),node("div",flag));
        detail.append(note);
      }
      box.append(detail);
    }
    $("domains").append(box);
  }
  $("profile").textContent="查看"+names[left]+"完整档案 →";
}
function change(next){
  key=next;
  render();
}
for(const topic of trial.domains) $("domain").add(new Option(topic.label,topic.id));
$("domain").onchange=e=>change(topics.get(e.target.value).keys[0]);
for(const side of ["left","right"]){
  for(const id of ids) $(side).add(new Option(names[id]+" · "+id,id));
  $(side).onchange=e=>choose(e.target.value,side);
}
$("year").onchange=e=>{y=e.target.value;render()};
$("metric").onchange=e=>change(e.target.value);
$("find").oninput=renderTable;
$("missing").onchange=renderTable;

const land = world.features.filter(f=>f.properties.id!=="ATA");
const projection = d3.geoNaturalEarth1().fitExtent([[8,8],[992,446]],{type:"FeatureCollection",features:land});
const path = d3.geoPath(projection);
const shapes=d3.select("#map").attr("viewBox","0 0 1000 454").selectAll("path").data(land)
  .join("path").attr("class","land").attr("d",path)
  .attr("data-interactive",f=>ids.includes(f.properties.id)?"":null)
  .attr("data-id",f=>f.properties.id)
  .on("click",(_,f)=>{if(ids.includes(f.properties.id)) inspect(f.properties.id)})
  .on("pointerenter",(_,f)=>{
    const id=f.properties.id;
    if(!ids.includes(id)) return;
    $("tooltip").hidden=false;
    $("tooltip").textContent=names[id]+" · "+valueFor(key,id);
  }).on("pointerleave",()=>{$("tooltip").hidden=true});
function renderMap(rows){
  const europe=key.startsWith("ESTAT.");
  $("map").setAttribute("viewBox",europe?"360 26 310 141":"0 0 1000 454");
  $("map").classList.toggle("regional",europe);
  const limits=metrics[key].limits;
  const stops=limits[1]===0?["#a34524","#e39971","#c5e5d7","#3d9f94","#064c4c"]:colors;
  const palette=Array.from({length:limits.length+1},(_,i)=>stops[limits.length?Math.round(4*i/limits.length):2]);
  const color=d3.scaleThreshold(limits,palette);
  const vals=new Map(rows.map(r=>[r.id,r.value]));
  shapes.attr("fill",f=>{
    const id=f.properties.id;
    return vals.has(id)?color(vals.get(id)):omitted(key,id)?"#c88442":ids.includes(id)?"#adafa9":"#f8f7f0";
  });
  $("legend").replaceChildren();
  const swatch=(fill,text)=>{
    const item=node("span"), chip=node("i");
    chip.style.background=fill;
    item.append(chip,text);
    $("legend").append(item);
  };
  palette.forEach((c,i)=>{
    const edge=j=>{
      const value=limits[j], label=show(key,{value});
      return limits.some(v=>v!==value&&show(key,{value:v})===label)?value+" "+metrics[key].unit:label;
    };
    swatch(c,!limits.length?"有值":i===0?"< "+edge(0):i===limits.length?"≥ "+edge(i-1):edge(i-1)+" 至 < "+edge(i));
  });
  swatch("#adafa9","缺测");
  if(ids.some(id=>omitted(key,id))) swatch("#c88442","按口径排除");
  swatch("#f8f7f0","排名范围外");
}
function renderPair(){
  $("left").value=left;
  $("right").value=right;
  $("pairYear").textContent=names[left]+" / "+names[right]+" · "+y+" 年";
  shapes.attr("data-active",f=>inspecting&&f.properties.id===left?"":null);
  const line = node("tr");
  for(const text of ["指标",names[left],names[right]]) line.append(node("th",text));
  $("pairHead").replaceChildren(line);
  $("pairRows").replaceChildren();
  const pairKeys=[...topicFor(key).keys];
  if(!pairKeys.includes(key))pairKeys.unshift(key);
  if(metrics[key].domain==="industry") pairKeys.push("EMBER.GEN.TWH",pop);
  for(const k of pairKeys){
    if(!metrics[k].years[y]) continue;
    const tr=node("tr",null,k===key?"selected":"");
    const label=node("td");
    label.append(action(metrics[k].label,()=>{change(k);$("title").scrollIntoView({block:"center"})}));
    tr.append(label);
    for(const id of [left,right]){
      const r=row(k,id);
      const td=node("td",valueFor(k,id));
      if(r) td.title=String(r.value)+" "+metrics[k].unit+" "+r.flag;
      tr.append(td);
    }
    $("pairRows").append(tr);
  }
  const a=row(key,left), b=row(key,right);
  const m=metrics[key];
  let diff;
  if(!a||!b) diff="本年有缺测或排除，无法比较两国的"+m.label+"。下表保留其他可查指标。";
  else {
    const delta=Math.abs(a.value-b.value);
    const amount=m.unit==="%"?(delta<0.005?delta.toPrecision(2):fmt(delta))+" 个百分点":show(key,{value:delta});
    diff=names[left]+"与"+names[right]+"的"+m.label+(delta===0?"相同。":"相差 "+amount+"。");
    const order=k=>row(k,left)&&row(k,right)?Math.sign(row(k,left).value-row(k,right).value):0;
    if([scale,weight,growth].includes(key) && order(scale)*order(weight)<0)
      diff+="两国按制造业规模和占 GDP 比重排序，先后次序正好相反。";
  }
  $("difference").textContent=diff;
  const route=(page,obj)=>"site/"+page+".html?"+new URLSearchParams(obj);
  const joint=pairKeys.filter(k=>k!==key && metrics[k].years[y]).slice(0,4);
  $("compare").href=route("compare",{ids:left+","+right,m:key,y,joint:joint.join(",")});
  $("profile").href=route("profile",{id:left,m:key,y,view:"strength"});
  $("spatial").href=route("index",{id:left,m:key,y,focus:1});
  $("directory").href=route("directory",{id:left});
  renderCountry();
  const state=new URLSearchParams({domain:m.domain,m:key,y,a:left,b:right});
  if(inspecting) state.set("view","country");
  $("gaps").href="coverage.html?"+state;
  history.replaceState(null,"","?"+state);
}
function records(){
  const rows=metrics[key].years[y];
  const seen=new Set(rows.map(r=>r.id));
  return rows.concat(ids.filter(id=>!seen.has(id)).map(id=>({id})));
}
function renderTable(){
  const q=$("find").value.trim().toUpperCase();
  const rows=records().filter(r=>(!$("missing").checked||r.value==null)&&(names[r.id]+r.id).includes(q));
  $("count").textContent=rows.length+" 国";
  $("unit").textContent=y+" 年 · "+metrics[key].unit;
  $("all").replaceChildren();
  for(const r of rows){
    const tr=node("tr");
    const country=node("td");
    country.append(action(names[r.id]+" "+r.id,()=>inspect(r.id)));
    tr.append(node("td",metrics[key].years[y].length>1?r.rank??"—":"—"),country,node("td",r.value==null?status(key,r.id):String(r.value)),node("td",comment(key,r)||"—"));
    $("all").append(tr);
  }
}
$("csv").onclick=()=>{
  const m=metrics[key], s=m.source;
  const data=[["国家","代码","年份","指标","指标代码","数值","单位","状态","样本名次","有值国家数","原表标记","来源","版本","来源地址","来源摘要","许可","范围"]];
  for(const r of records()) data.push([names[r.id],r.id,y,m.label,key,r.value,m.unit,status(key,r.id),m.years[y].length>1?r.rank:null,m.years[y].length,comment(key,r),s.source,s.release,s.url,s.sha,s.terms,trial.scope]);
  const str=data.map(line=>line.map(v=>'"'+String(v??"").replaceAll('"','""')+'"').join(",")).join("\r\n");
  const url=URL.createObjectURL(new Blob(["\ufeff",str],{type:"text/csv;charset=utf-8"}));
  const link=node("a");
  link.href=url;
  link.download=key+"-"+y+".csv";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(url),3000);
};
function observation(rows){
  const m=metrics[key], n=rows.length;
  const count=check=>rows.filter(r=>check(r.value)).length;
  const median=show(key,{value:d3.median(rows,r=>r.value)});
  if(n===1) return "仅"+names[rows[0].id]+"有值（"+show(key,rows[0])+"），不作跨国排名。";
  if(growthKeys.has(key))
    return m.label+"为正的有 "+count(v=>v>0)+" 国，为负的有 "+count(v=>v<0)+" 国，持平 "+count(v=>v===0)+" 国。";
  if(key==="EG.IMP.CONS.ZS")
    return count(v=>v>0)+" 国为能源净进口国，"+count(v=>v<0)+" 国为净出口国，净额为零的有 "+count(v=>v===0)+" 国。";
  if(key==="UIS.EXPGDP.TOT" || key==="GB.XPD.RSDV.GD.ZS"){
    const other=key==="UIS.EXPGDP.TOT"?"GB.XPD.RSDV.GD.ZS":"UIS.EXPGDP.TOT";
    const shared=rows.filter(r=>row(other,r.id)).length;
    return "研发支出占 GDP 达 2% 的有 "+count(v=>v>=2)+" 国。"+
      (metrics[other].years[y]?"UIS 和 WDI 同时有值的有 "+shared+" 国。":"本年没有 WDI 研发占比可供对照。");
  }
  const bands={
    "SP.POP.65UP.TO.ZS":20, "SP.URB.TOTL.IN.ZS":50, "IT.NET.USER.ZS":90,
    "SH.H2O.BASW.ZS":90, "ESTAT.COFOG2":2, "AG.LND.ARBL.ZS":20,
    "SL.AGR.EMPL.ZS":30, "NV.IND.MANF.ZS":20, "TX.VAL.MANF.ZS.UN":50
  };
  if(bands[key]) return m.label.split(" · ")[0]+"达到 "+bands[key]+"% 的有 "+count(v=>v>=bands[key])+" 国，样本中位数为 "+median+"。";
  if([scale,pop,"NY.GDP.MKTP.CD","NY.GDP.MKTP.PP.CD","AG.PRD.CREL.MT","EMBER.GEN.TWH","EIA.OIL.PROD"].includes(key)){
    const first=rows.slice(0,5);
    const share=100*d3.sum(first,r=>r.value)/d3.sum(rows,r=>r.value);
    return first.slice(0,3).map(r=>names[r.id]).join("、")+"的"+m.label+"居前三，前五国合计占样本总量的 "+fmt(share)+"%。";
  }
  return m.label+"的样本中位数为 "+median+"，最高值为 "+show(key,rows[0])+"（"+names[rows[0].id]+"）。";
}
function render(){
  const m=metrics[key], years=Object.keys(m.years), topic=topicFor(key);
  const requested=y;
  if(!years.includes(y)) y=years.includes("2024")?"2024":years.at(-1);
  $("topic").textContent=topic.title;
  document.title=topic.title+" · 经纬志";
  $("domain").value=topic.id;
  $("gaps").hidden=!trial.coverage;
  $("metric").replaceChildren(...topic.keys.map(k=>new Option(mapLabel(k),k)));
  const groups=new Map();
  for(const k of topic.more||[]){
    const label=metrics[k].topic;
    if(!groups.has(label)){
      const group=node("optgroup");
      group.label=label;
      groups.set(label,group);
      $("metric").append(group);
    }
    groups.get(label).append(new Option(mapLabel(k),k));
  }
  $("year").replaceChildren(...years.map(year=>new Option(year+" 年",year)));
  $("year").value=y;
  $("metric").value=key;
  const rows=m.years[y];
  $("observation").textContent=y+" 年，"+(rows.length===1?"":rows.length+" 个有值国家中，")+observation(rows);
  $("title").textContent=mapLabel(key)+" · "+(key.startsWith("UIS.EXPPPP.")?(key.endsWith("CONST")?"2017 年价":"当年价"):m.unit);
  $("coverage").textContent=rows.length+" / "+ids.length+" 国有值";
  const lost=metrics[key].years["2021"]?.slice(0,5).filter(r=>!row(key,r.id))||[];
  $("caution").textContent=(requested!==y?"该指标未收录所选年份，已切至 "+y+" 年。":"")+
    (topic.id==="military"?(key.startsWith("ESTAT.")?"仅覆盖 Eurostat 收录的部分欧洲国家。":"SIPRI 军费与 Eurostat 政府职能统计分别列示。")+"支出不代表军事实力。":
    (lost.length && rows.length>=50?lost.map(r=>names[r.id]).join("、")+"在 "+y+" 年缺测。":"")+
    (key.startsWith("USGS")||key.startsWith("WSA.")?"原表仅单列部分生产国。":key==="OICA.VEHICLES"?"部分国家为估计、厂商缺报或仅统计乘用车，详见逐国脚注。":"")+"未单列中国大陆及港澳台，统计仅代表有值样本。");
  $("reading").textContent=m.guide;
  if(m.base){
    $("reading").prepend("2025 年独立来源 · "+m.kind+"。");
    $("caution").textContent="本图采用"+m.source.source+"的独立资料。"+(rows.length===1?"仅一国有值，不排名。":"排名仅限本表有值国家。")+(m.kind==="相关口径"?"与原指标定义或单位有别。":"");
  }else if(!m.years["2025"] && trial.alternates?.[key]){
    for(const k of trial.alternates[key]){
      const a=node("a","2025 · "+mapLabel(k)+" ↗");
      a.href="?"+new URLSearchParams({m:k,y:"2025",a:left,b:right,...(inspecting?{view:"country"}:{})});
      $("reading").append("　",a);
    }
  }
  $("rankTitle").textContent=rows.length>1?"样本排名":"唯一观测";
  $("top").replaceChildren();
  for(const r of rows.slice(0,8)){
    const btn=action("",()=>inspect(r.id),"rank");
    btn.dataset.id=r.id;
    btn.style.setProperty("--w",rows.length>1&&rows[0].value>0?Math.max(0,r.value/rows[0].value*100)+"%":"0%");
    btn.append(node("small",rows.length>1?r.rank:"—"),node("span",names[r.id]),node("b",show(key,r)));
    $("top").append(btn);
  }
  const s=m.source;
  $("meta").textContent=[m.label,key,s.source,s.release,s.terms].join("　·　");
  for(const [text,url] of [["原件",s.url],["定义",s.doc],["许可",s.terms_url]]){
    if(!url)continue;
    const a=node("a",text+" ↗");
    a.href=url;
    $("meta").append("　",a);
  }
  $("scope").textContent=trial.scope+" 各列独立按所选年份取值，不跨年补缺。样本仅一国时不排名。各指标分级界限跨年固定。外部来源链接需要网络。";
  $("raw").textContent=[s.description,s.provider,"来源 SHA-256　"+s.sha,"站点清单 SHA-256　"+trial.manifest].join("\n");
  renderMap(rows);
  renderPair();
  renderTable();
}
render();
