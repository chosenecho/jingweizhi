"use strict";
mount("flows");
const tabs={rail:"客运铁路",roads:"公路里程",motor:"公路运输",goods:"货运品类",ports:"港湾货物",airports:"民用机场",trade:"对外贸易",monthly:"月度进出口"};
let tab=Object.hasOwn(tabs,params.get("tab"))?params.get("tab"):"rail";
const prior=[2020,2021,2022,2023,2024],mapPref=new Map(JP.geo.features.map(f=>[f.properties.code,f.properties]));
const yearValues=(name)=>JP.rows.filter(r=>r[9]&&r[1]===name).map(r=>[r[3],r[5]]);
const prefName=k=>mapPref.get(k)?.zh||k;
const partnerName=r=>[FLOW.trade[r.partner],r.label].filter(Boolean).join("　");
const api={
 rail:{title:"按运营方与线路查车站记录",name:"运营方 / 线路",files:[["jp_rail_summary.csv","年度覆盖"],["jp_station_locality.csv","站段与行政区"],["jp_rail_operators.csv","运营方和线路"],["jp_station_changes.csv","增减记录"]],info:"按客运铁路 N02 原始运营方和线路名分组，一座换乘站可能有多条记录。2021 年原文件未列车站和站组代码。",rows:FLOW.rail,key:r=>r.operator+"　"+r.line,series:"站段记录数",label:"条",values:RAILHISTORY.years.map(r=>[r.year,r.station_records]),columns:{station_records:"站段记录",parts:"线路几何分段"},description:"五期客运铁路图均可查阅。轨道结构、曲线概化和分段方式会影响线段数。新增、减少、改名都能改变表中的数量。"},
 roads:{title:"都道府县道路里程",name:"都道府县",files:[["jp_roads_by_pref.csv","道路分县表"],["jp_highways.geojson","2025 高速道路 GIS"]],info:"按各年 3 月 31 日道路现况，含所在县内政令指定都市。原表以米保存，除以 1,000 得到公里。",rows:ROADPREF,key:r=>prefName(r.code)+"　"+mapPref.get(r.code).ja,series:"全国道路实际延长",label:"公里",values:prior.map(y=>[y,ROADPREF.filter(r=>r.year===y).reduce((s,r)=>s+r.actual_km,0)]),columns:{actual_km:"实际延长 km",gross_km:"总延长 km",improved_km:"改良 km",paved_ex_simple_km:"铺装¹ km",sidewalk_km:"设人行道 km"},description:"总延长含重用和未供用路段，实际延长按国土交通省统计定义扣除相应项目。¹ 铺装项不含简易铺装。"},
 motor:{title:"各地货车与巴士运输量",name:"都道府县",files:[["jp_motor_pref.csv","地区年度表"],["jp_motor_total.csv","全国年度表"]],info:"日本财年。货车和营业巴士按支局汇总，北海道合并七个支局。运输统计是按原表调查归属的工作量，不能作为地区间起讫流量。",rows:MOTOR.pref.map(r=>({...r,files:[[r.tonnes_source,"C 行 "+r.truck_rows],[r.tkm_source,"C 行 "+r.truck_rows],[r.bus_source,"C、D、K、L 行 "+r.bus_rows]]})),key:r=>prefName(r.code)+"　"+mapPref.get(r.code).ja,series:"全国线路巴士旅客人次",label:"亿人次",values:MOTOR.totals.map(r=>[r.year,r.bus_thousand/1e5]),columns:{truck_kt:"货运量 千吨",truck_ktkm:"货运周转 千吨公里",bus_thousand:"线路巴士 千人次",bus_kpkm:"线路巴士 千人公里",charter_thousand:"包车 千人次",charter_kpkm:"包车 千人公里"},description:"线路巴士合计包含一般与高速线路。包车另列。分区表先取整，再加总时会产生尾差，全国原表单列保留。"},
 goods:{title:"公路运输的 41 类货物",name:"货物 / 原分类",files:[["jp_truck_goods.csv","品类年度表"],["jp_motor_total.csv","全国年度表"]],info:"日本财年，全国汇总。各货类按国土交通省原表区分，未分类一行五年均无数值。周转量原表单位为千吨公里。",rows:MOTOR.goods.map(r=>({...r,files:[[r.tonnes_source,r.cell],[r.tkm_source,r.cell]]})),key:r=>r.commodity+"　"+r.ja,series:"全国货车运输量",label:"亿吨",values:MOTOR.totals.map(r=>[r.year,r.truck_kt/1e5]),columns:{thousand_tonnes:"货重 千吨",thousand_tkm:"周转量 千吨公里"},description:"货重与周转量分别取自同一版年报，总量与各地分表总数交叉核对。点击品目可查看五年序列。"},
 ports:{title:"按地区和港口查看吞吐量",name:"地区 / 港口",files:[["jp_ports.csv","五期港口统计"]],info:"历年按自然年。港口名与地区合用以区分同名港。进出口及沿海出入使用货物吨数。该表和集装箱 TEU 不可相加。",rows:COMMERCIAL.ports,key:r=>r.pref+"　"+r.name,series:"全国港湾装卸量",label:"亿吨",values:COMMERCIAL.summary.map(r=>[r.year,r.port_total/1e8]),columns:{tonnes:"吞吐量 t",export_t:"出口 t",import_t:"进口 t",domestic_out:"国内运出 t",domestic_in:"国内运入 t"},description:"统计覆盖甲、乙两类港湾。每年逐港合计经两类分表核对，再与全国总表核对。内贸运输可能同时记录起运和到达。"},
 airports:{title:"民用机场客货与着陆架次",name:"机场",files:[["jp_airports.csv","机场五年统计"]],info:"按自然年。仅取公司管理、国家管理、特定地方管理及地方管理四类，不计共用机场或其他类别。国际线含原表的过境客。",rows:COMMERCIAL.airports,key:r=>[FLOW.air[r.name],r.name].filter((n,i,a)=>n&&a.indexOf(n)===i).join("　"),series:"82 座机场合计客流",label:"亿人次",values:years.map(y=>[y,COMMERCIAL.airports.filter(r=>r.year===y).reduce((s,r)=>s+(r.passengers||0),0)/1e8]),columns:{passengers:"旅客人次",domestic:"国内人次",international:"国际人次",cargo_t:"货物 t",landings:"着陆架次"},description:"两端机场都可能记录同一位乘客。合计反映机场活动量。分机场原始零值按原表保留。"},
 trade:{title:"贸易伙伴与九类商品",name:"海关代码与伙伴",files:[["jp_trade_partners.csv","伙伴年度表"],["jp_trade_goods.csv","商品分表"]],info:"金额单位为百万日元，下载原始 CSV 为千日元。伙伴使用日本海关代码及其英文缩写，显示有贸易记录的伙伴。已按研究范围筛选，伙伴之和不等于全国总额。",rows:TRADE.partners,key:r=>r.partner+"　"+partnerName(r),series:"海关贸易差额",label:"万亿日元",values:yearValues("海关出口").map(([y,v])=>[y,(v-yearValues("海关进口").find(p=>p[0]===y)[1])/1e9]),bar:true,columns:{volume:"进出口合计",out:"出口",inside:"进口",balance:"差额"},modes:[["partners","贸易伙伴"],["世界","世界商品"],["美国","对美商品"],["韩国","对韩商品"]],description:"全国商品统计保留海关总额。差额按出口减进口计算，未扣除汇率和价格影响。单一年度的进出口额不能表示替代能力。"},
 monthly:{title:"月度进出口与发布状态",name:"月份",files:[["jp_trade_monthly.csv","海关月表"]],info:"月表显示百万日元。2021 至 2025 年逐月加总等于各年确定值。2026 年暂列 1 至 10 月，未发布的月份留空。",rows:TRADE.monthly,key:r=>r.month+" 月",series:"月度进出口合计",label:"万亿日元",values:[],columns:{volume:"进出口合计",out:"出口",inside:"进口",balance:"差额"},description:"2026 年 1 至 9 月为进出口确报。10 月出口为确报，进口为九位码速报。本页只在相同月份之间进行对照。"}
};
const spec=api[tab],periods=["roads","ports"].includes(tab)?prior:tab==="monthly"?[...years,2026]:years;
let models=[],results=[],page=0,key,columns,pick,ident;
$("channels").innerHTML=Object.entries(tabs).map(([k,t])=>`<a href="flows.html?tab=${k}" class="btn ${k===tab?"active":""}" ${k===tab?'aria-current="page"':""}>${t}</a>`).join("");
$("flowHeading").textContent=spec.title;
$("flowTitle").textContent=spec.series;
$("flowName").textContent="如何读这组数";
$("flowKicker").textContent=periods[0]+"–"+periods.at(-1)+"　/　"+spec.label;
$("modeField").hidden=!spec.modes;
selectMenu($("flowMode"),spec.modes||[["n","默认"]],params.get("mode")||"partners");
selectMenu($("flowYear"),periods.map(y=>[y,y]),periods.includes(+params.get("year"))?params.get("year"):periods.at(-1));
$("dataPanel").innerHTML=`<h2>数据与来源</h2><div class="controls">${spec.files.map(([f,t])=>`<a class="btn" href="${f}" download>${t} ↓</a>`).join("")}<a class="btn" href="guide.html#japan">全部下载 →</a></div><div id="sourceList"></div>`;
function money(a){const x=a.exports_kJPY/1000,y=a.imports_kJPY/1000;return {...a,out:x,inside:y,volume:x+y,balance:x-y}}
function prepare(){
 const mode=$("flowMode").value,year=+$("flowYear").value;
 let rows=spec.rows;key=spec.key;columns=spec.columns;ident=spec.name;
 $("flowMethod").textContent=spec.info;
 if(tab==="trade"&&mode!=="partners"){
  const pairs=new Map();
  for(const r of TRADE.goods.filter(r=>r.partner===mode)){
   const k=r.year+"/"+r.category;if(!pairs.has(k))pairs.set(k,{name:r.category,year:r.year,files:[]});
   const v=pairs.get(k);v[r.direction==="出口"?"exports_kJPY":"imports_kJPY"]=r.value_kJPY;v.files.push([r.source,r.cell])
  }
  rows=[...pairs.values()];key=r=>r.name;ident=mode+" · 商品";
  $("flowMethod").textContent="金额单位为百万日元。每年按海关九类商品归并，双向金额分别核对至总表。上方图表为全国差额。"
 }
 if(tab==="trade"||tab==="monthly")rows=rows.map(money);
 models=rows;
 const order=Object.entries(columns);
 if(tab==="monthly")order.unshift(["month","月份顺序"]);
 selectMenu($("flowSort"),[...order,["a","名称"]],order[0][0]);page=0;
 const files=[...new Set(rows.flatMap(r=>r.source?[r.source]:r.files?.map(t=>t[0])||[]))];
 $("sourceList").innerHTML=tab==="rail"?`<p>日本国土交通省国土数值信息 · ${years.map(y=>link("https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N02-"+y+".html",y+" N02")).join("　")}</p>`:`<details><summary>核对原始资料 · ${files.length} 份</summary>${files.map(s=>sourceItem(JP.sources[s])).join("")}</details>`;
 drawAll()
}


function normalizeQuery(v){return norm(v).replace(/东/g,"東").replace(/滨/g,"浜").replace(/广/g,"広").replace(/车/g,"車").replace(/岛/g,"島").replace(/关/g,"関")}
function fileLinks(r){
 if(tab==="rail")return link("https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N02-"+r.year+".html","N02 "+r.year);
 return (r.files||[[r.source,r.locator||r.rows&&("行 "+r.rows)||"行 "+r.row+(r.column?"，列 "+r.column:"")]]).map(([s,t])=>link(JP.sources[s].url,s+" · "+t)).join("　")
}
function drawAll(){
 const year=+$("flowYear").value,sort=$("flowSort").value,q=normalizeQuery($("flowSearch").value);
 results=models.filter(r=>r.year===year&&normalizeQuery([key(r),r.category||"",r.code||"",r.status||""].join(" ")).includes(q));
 results.sort((a,b)=>sort==="a"?key(a).localeCompare(key(b),"zh"):sort==="month"?a.month-b.month:a[sort]==null?(b[sort]==null?0:1):b[sort]==null?-1:b[sort]-a[sort]);
 $("totalRows").textContent=year+" 年 · "+fmt(results.length)+" 条";
 $("flowExport").disabled=!results.length;
 const vals=tab==="monthly"?models.filter(r=>r.year===year).map(r=>[r.month+"月",r.volume/1e6]):spec.values;
 if(tab==="monthly")$("flowKicker").textContent=year+"　/　万亿日元";
 const [ya,a]=vals[0],[yb,b]=vals.at(-1);
 const detail=tab==="monthly"?"同年已公布月份":spec.bar?"首末两年差额变化":"首末期变化";
 const tail=spec.bar?signed(b-a," 万亿日元"):tab==="monthly"?vals.length+" 个月":signed(diff(b,a),"%");
 $("flowTrend").innerHTML=chart(vals,{unit:spec.label,height:176,desc:spec.series,bar:spec.bar||tab==="monthly",precision:a>1000?0:2});
 $("flowFacts").innerHTML=`<div class="smalllist"><div><span>${ya}</span><b>${fmt(a,3)} ${spec.label}</b></div><div><span>${yb}</span><b>${fmt(b,3)} ${spec.label}</b></div><div><span>${detail}</span><b>${tail}</b></div></div><p class="note">${esc(spec.description)}</p>`;
 const per=24,count=Math.max(1,Math.ceil(results.length/per));
 page=Math.min(page,count-1);
 const subset=results.slice(page*per,page*per+per);
 $("rows").innerHTML=results.length?`<table><thead><tr><th scope="col">${esc(ident)}</th>${Object.values(columns).map(t=>`<th scope="col">${esc(t)}</th>`).join("")}${tab==="monthly"?"<th>状态</th>":""}</tr></thead><tbody>${subset.map((r,i)=>`<tr><th scope="row"><button data-item="${page*per+i}">${esc(key(r))} ↗</button></th>${Object.keys(columns).map(k=>`<td>${fmt(r[k],3)}</td>`).join("")}${tab==="monthly"?`<td>${esc(r.status)}</td>`:""}</tr>`).join("")}</tbody></table>`:'<p class="empty">没有匹配的条目。请尝试简称、日文原名或清除搜索条件。</p>';
 $("pagination").innerHTML=count<=1?"":`<button data-step="-1" ${page?"":"disabled"}>上一页</button>第 ${page+1} / ${count} 页<button data-step="1" ${page+1<count?"":"disabled"}>下一页</button>`;
 extras(year)
}
function inspectItem(i){
 const sel=results[i],items=models.filter(r=>key(r)===key(sel)).sort((a,b)=>a.year-b.year);
 const field=Object.hasOwn(columns,$("flowSort").value)?$("flowSort").value:Object.keys(columns)[0];
 const values=periods.map(y=>[y,items.find(r=>r.year===y)?.[field]]);
 const href=["roads","motor"].includes(tab)?route("regions",{pref:sel.code,highway:1}):tab==="rail"?route("regions",{rail:sel.year,stops:1}):null;
 overlay(key(sel),`<h3>${esc(columns[field])}</h3>${chart(values,{unit:columns[field],bar:true,precision:2})}<div class="table" tabindex="0"><table><thead><tr><th>年度</th>${Object.values(columns).map(c=>`<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${items.map(r=>`<tr><th scope="row">${r.year}</th>${Object.keys(columns).map(k=>`<td>${fmt(r[k],3)}</td>`).join("")}</tr>`).join("")}</tbody></table></div><p class="note">${esc($("flowMethod").textContent)}</p>${href?`<p><a href="${href}">在日本地图中查看该图层 →</a></p>`:""}<hr>${items.map(r=>`<p>${r.year}　${fileLinks(r)}</p>`).join("")}`)
}
function extras(y){
 if(tab==="rail"){
  const rows=RAILHISTORY.changes.filter(r=>r.year===y);
  const summary=RAILHISTORY.years.find(r=>r.year===y);
  const a=rows.reduce((v,r)=>v+Math.max(0,r.delta),0),b=rows.reduce((v,r)=>v+Math.max(0,-r.delta),0);
  $("extra").innerHTML=`<div class="caption"><h2>${y} 年的站名记录变化</h2><a class="btn" href="regions.html?rail=${y}&stops=1">地图查站 →</a></div><p>本期有 ${fmt(summary.operators)} 个运营方名称、${fmt(summary.station_records)} 条站段记录，${y===2021?"原件未提供站组代码":"有 "+fmt(summary.groups)+" 个不同站组代码"}。${y===2021?"这是第一期，没有前期对照。":"对照前一年，同一运营方、线路、站名组合的记录增加 "+a+" 条、减少 "+b+" 条。"}</p><p class="note">站段中点按统一行政边界匹配，每期有 ${summary.unassigned} 条缺少唯一匹配。原始名称改变也会造成同一地点的一增一减，不据此断定停运或开通。</p>${rows.length?`<details><summary>展开 ${rows.length} 条名称组合变化</summary><div class="table" tabindex="0" style="max-height:385px"><table><thead><tr><th>运营方</th><th>线路</th><th>车站</th><th>上期</th><th>本期</th></tr></thead><tbody>${rows.map(r=>`<tr><td>${esc(r.operator)}</td><td>${esc(r.line)}</td><td>${esc(r.name)}</td><td>${r.previous}</td><td>${r.current}</td></tr>`).join("")}</tbody></table></div></details>`:""}`;return
 }
 if(["monthly","trade"].includes(tab)){
  const months=TRADE.monthly.filter(r=>r.year===2026),rTotal=(k,y)=>TRADE.monthly.filter(r=>r.year===y&&r.month<=months.length).reduce((v,r)=>v+r[k],0);
  $("extra").innerHTML=`<h2>只比较相同月份</h2><p>2026 年 1 至 ${months.length} 月与上年同期相比，海关出口额变动 ${signed(diff(rTotal("exports_kJPY",2026),rTotal("exports_kJPY",2025)),"%")}，进口额变动 ${signed(diff(rTotal("imports_kJPY",2026),rTotal("imports_kJPY",2025)),"%")}。按日元名义金额计算。2026 年 10 月进口仍是九位码速报。</p><p>${link(JP.sources["d41ma.csv"].url,"日本海关月表")}</p>`;return
 }
 const km=["公路","铁路","沿海"].map(t=>{
  const volume=new Map(yearValues(t+"货运量")),work=new Map(yearValues(t+"货运周转量"));return [t,...years.map(y=>1000*work.get(y)/volume.get(y))]
 });
 $("extra").innerHTML=`<h2>不同运输方式的平均运距</h2><p>用百万吨公里乘 1,000，再除以千吨，得到各财年的平均运输公里数。表中数量是全国货运统计，和分港或分机场的装卸量口径不同。</p><div class="table" tabindex="0" style="margin:13px 0"><table><thead><tr><th>平均运距 km</th>${years.map(y=>`<th>${y}</th>`).join("")}</tr></thead><tbody>${km.map(([mode,...v])=>`<tr><th scope="row">${mode}</th>${v.map(n=>`<td>${fmt(n,1)}</td>`).join("")}</tr>`).join("")}</tbody></table></div><a href="japan.html?domain=4#topics">核对全国运输量 →</a>`
}
$("flowMode").onchange=()=>{$("flowSearch").value="";prepare()};
$("flowSearch").oninput=debounce(()=>{page=0;drawAll()});
$("flowYear").onchange=$("flowSort").onchange=()=>{page=0;drawAll()};
$("rows").onclick=e=>{const b=e.target.closest("[data-item]");if(b)inspectItem(+b.dataset.item)};
$("pagination").onclick=e=>{if(e.target.dataset.step){page+=+e.target.dataset.step;drawAll();$("rows").scrollTop=0}};
$("flowExport").onclick=()=>saveCsv("JPN-"+tab+"-"+$("flowYear").value+".csv",[ident,"年",...Object.values(columns),...(["monthly","trade"].includes(tab)?["币值单位"]:[]),"状态","来源"],results.map(r=>[key(r),r.year,...Object.keys(columns).map(k=>r[k]),...(["monthly","trade"].includes(tab)?["百万日元"]:[]),r.status||"",r.source?JP.sources[r.source]?.url:r.files?.map(([s])=>JP.sources[s].url).join(" | ")||"N02-"+r.year]));
prepare()

