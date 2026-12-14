"use strict";
mount("japan");
const notesJP=[
 ["日本国土地理院公布的 2026 年国土面积为 377,974.87 平方公里。琵琶湖面积为 669.22 平方公里。面积统计包含内陆水域，和世界银行的土地面积不能直接相减。","土地利用是 2021 年的网格快照。地形和坡度由 60 角秒高程计算，不能代替工程测量。","国土面积","01010 01040.xlsx landlist etopo.tif","regions.html?layer=landjp","查看土地利用"],
 ["2025 年正式普查人口为 122,972,528 人。和 2020 年比较，1,892 个统计单元中有 234 个人口增加，全国人口减少 2.52%。劳动力调查记录的就业人数则从 2021 年的 6,713 万升至 2025 年的 6,828 万。","政令指定都市使用下辖区，父级市不再重复相加。年龄表、就业调查与在留外国人统计的统计对象不同。","就业人数","pop25.xlsx age25.xlsx 1901a.xlsx","regions.html?layer=change_pct","查看各地人口变化"],
 ["2021 至 2025 财年，铁路客运量增长 28.1%，货运周转量下降约 2.2%。同期新干线客运量从 1.95 亿人次升至约 4.15 亿人次。","线路图为 N02 客运铁路。一个车站可对应多条线路、多个站码。图上的线段数和营业里程分别统计。","铁路客运量","train train2021.xlsx 1307a.xlsx","flows.html?tab=rail","查阅五期铁路变化"],
 ["2025 财年公路货运量同比减少约 2.6%，周转量减少约 7.0%。同一口径的吨公里除以吨数，得到的平均运距从约 62 公里降至约 59 公里。","3 月末里程来自道路统计年报。部分地方资料滞后，铺装长度不包含简易铺装。公路空间图层只表示高速道路现状。","公路货运周转量","truck truckkm road2025-5.xlsx","flows.html?tab=roads","比较各地道路里程"],
 ["2024 自然年港湾货物吞吐合计约 24.54 亿吨。2025 财年沿海货运约 2.97 亿吨。前者记录装卸，后者记录运输，同一批货物可能在多个港口登记。","港湾统计止于 2024 年年报。这些数据没有提供可单列的全国内河五年序列。","沿海货运量","shipsummary p2024-0.xlsx","flows.html?tab=ports","查询历年分港统计"],
 ["2025 财年国内定期航班客运约 1.125 亿人次，国内货物重量同比减少约 9.5%。机场管理表将乘客的进港和出港分别记录，因此各机场客流合计大于航空运输人数。","分机场表限四类民用管理机场，保留过境处理口径。承运货物和含邮件、超额行李的货邮等指标分列。","国内定期航班客运量","air airports.xlsx","flows.html?tab=airports","查看民航机场年表"],
 ["2024 财年一次能源国内产出为 3,436 PJ，约占国内供应量 17,461 PJ 的 19.7%。当年发电 934,504 GWh，其中核电占约 9.6%。能源来源和发电结构是两个不同的分母。","总发电量还含生物质、废弃物等来源，表列分项无法完全相加。自用和电力事业者计量位置有差异。","发电量合计","11020 11130.xlsx"],
 ["2021 至 2025 年粗钢产量下降约 16.3%，同期制造业综合生产指数下降约 4.3%。材料产量与各行业综合走势并不一致。按行业检索可继续核对出货额、就业和增加值。","事业所和就业人数按调查年 6 月 1 日记，金额按前一自然年记。2025 年调查更新了母体名录，比较前后两年时可查看重算参考版。29 人及以下事业所采用粗增加值。2021 年旧普查有规模门槛，另列对照。","粗钢产量","09040 09160 09030.xlsx mfg25-3.xlsx mfg24-1.xlsx y7309030.xlsx","#production","比较行业与两种统计范围"],
 ["2025 财年按供给热量计算的粮食自给率为 37%，按生产额计算为 66%。按重量分别观察，大米自给率为 95%，小麦为 16%。总量掩盖了不同食品的供给结构。","2025 财年为概算。平衡表包括母类与子项，不能跨项累加。播种面积可能含复种。饮水与供水覆盖指标另见地区数据。","粮食自给率·供给热量","maff foodself.xls food25.xlsx food21.csv food22.csv food23.csv","regions.html?level=city","查地区统计"],
 ["2025 年海关进口比出口多约 3.17 万亿日元，同年经常账户顺差约 32.24 万亿日元。经常账户还包括服务和收入等项目。","国别商品表仅对世界、美国和韩国细分。伙伴记录按研究范围筛选，全国总额仍用海关原值。","海关出口","customs 06070 d51ca.csv d61ca.csv","flows.html?tab=trade","查商品、伙伴和月度贸易"],
 ["从 2021 年到 2025 年，消费价格指数从 99.8 升至 111.9。同期比较名义金额时，必须考虑价格变化。中央政府债务是财年末存量，年度国债费则是一年内的支出。","一般会计支出将已执行的决算、补正预算、初始预算分列。实际 GDP 采用 2020 年链式价格。","居民消费价格指数","2004a.xlsx 05060.xlsx 0503b.xlsx"],
 ["光纤入户合约数从 2021 财年末的 3,769.8 万份增至 2025 财年末的 4,148.1 万份。2025 年专利申请达到 358,317 件，注册为 184,807 件。","合约数不能折算为独立用户数。当年注册可能对应早年申请，两个数相除不能得到审批通过率。","专利申请","1802a.xlsx 12050.xlsx"],
 ["白皮书资料 10 下栏的初始预算由 2021 财年的 53,422 亿日元增至 2026 财年的 90,353 亿日元。2026 年上栏为 88,093 亿日元，差额来自统计范围。","上下栏范围见原表注 1 至 3。比例分母是预算编制时的 GDP 预测。一般会计、合同额、整备计划与国际军费统计各自独立，均不直接代表行动能力。","防卫相关经费·初始预算·白皮书下栏","defannual.pdf mod 0503b.xlsx","japan.html#caseList","查制度与历史资料"],
 ["2024 年自然灾害损失统计约为 1.97 万亿日元。灾损属于当年冲击，安置入住率与跨年离家人数才有助于观察长期恢复。下方分别列出石川县和复兴厅的记录。","损失额受灾害规模、价格与统计范围影响。不能仅凭损失金额对防灾水平排名。","自然灾害损失","29010 noto.pdf rehab.pdf","japan.html#recovery","查看恢复曲线"],
 ["按赠款等值，日本 2023 年官方发展援助达到 196 亿美元，2025 年暂定约 162.18 亿美元，占当年国民总收入的 0.35%。","赠款等值与净支出对贷款的计算不同。外务省数据有人工核读项，保留原始链接和表号。","ODA赠款等值","oda-history mofa oda-ratio epa","japan.html#caseList","查国际协定生效时间"]
];
const japanRecords=new Map();
for(const [domain,name,unit,y,period,value,source,locator,kind,preferred] of JP.rows){
 if(!japanRecords.has(name))japanRecords.set(name,{domain,name,unit,period,values:{},refs:{},versions:{}});
 const m=japanRecords.get(name);
 if(preferred){m.values[y]=value;m.refs[y]={source,locator,kind,period}}
 else (m.versions[y]??=[]).push({source,locator,kind,period,value})
}
const jpSeries=[...japanRecords.values()];
const jt={title:"日本",id:"JPN",series:jpSeries,initial:3,sources:Object.entries(JP.sources).map(([id,m])=>({id,...m})),sections:notesJP.map(([text,limit,primary,keys,url,label],i)=>({domain:i+1,text,limit,primary,sources:keys.split(" "),more:url?`<a href="${url}">${label} →</a>`:""}))};
$("jpStats").innerHTML=[[jpSeries.length,"全国指标"],[jpSeries.filter(m=>years.every(y=>Number.isFinite(m.values[y]))).length,"完整五年"],[1892,"地区单元"]].map(([v,n])=>`<div><span class="stat">${fmt(v)}</span><small>${n}</small></div>`).join("");
study("jpStudy",jt);


const prefLocal=JP.geo.features.map(f=>f.properties).sort((a,b)=>a.code.localeCompare(b.code));
const stationFields={mean_c:["年均温","℃","meanC"],rain_mm:["年降水量","毫米","rainMM"],sun_h:["年日照","小时","sunHours"],wettest_day_mm:["最大日降水量","毫米"],max_c:["年极端最高气温","℃"],min_c:["年极端最低气温","℃"]};
selectMenu($("pref"),prefLocal.map(p=>[p.code,p.code+"　"+p.zh+"　"+p.ja]),params.get("pref")||"JP-13");
selectMenu($("weather"),Object.entries(stationFields).map(([k,v])=>[k,v[0]]),"mean_c");
const miniScale=d3.scaleLinear([-7,0,3],["#e09662","#e9ece0","#20c399"]).clamp(true);
const projJP=d3.geoMercator().fitExtent([[18,14],[475,321]],JP.geo);
const miniPaths=d3.select("#jpMini").selectAll("path").data(JP.geo.features).join("path").attr("d",d3.geoPath(projJP)).attr("fill",f=>miniScale(CENSUSPREF[f.properties.code].change_pct)).on("click",(e,d)=>{$("pref").value=d.properties.code;showPref()});
miniPaths.append("title").text(d=>d.properties.zh+" "+signed(CENSUSPREF[d.properties.code].change_pct,"%"));
function showPref(){
 let k=$("pref").value,p=prefLocal.find(r=>r.code===k),c=CENSUSPREF[k];
 $("miniCaption").innerHTML=`${esc(p.zh)} · 2020–2025<br><b>${signed(c.change_pct,"%")}</b>`;
 miniPaths.classed("active",d=>d.properties.code===k);
 $("prefOpen").href=route("regions",{pref:k});
 $("prefFacts").innerHTML=[["2025 普查人口",fmt(c.pop2025)+" 人"],["五年增减",signed(c.pop2025-c.pop2020," 人")],["65 岁及以上",pct(p.over65pct2025)],["人口集中地区占比",pct(100*c.did_population/c.pop2025)],["2026 年 4 月面积",fmt(p.area2026)+" km²"],["2024 年受灾人数",fmt(p.affected2024)+" 人"]].map(([a,b])=>`<div><small>${a}</small><b>${b}</b></div>`).join("");
 const field=$("weather").value,[t,u,ref]=stationFields[field],rows=CLIMATE.filter(r=>r.code===k);
 $("climateHead").textContent=p.station+" · 气象站";
 $("climatePlot").innerHTML=chart(rows.map(r=>[r.year,r[field]]),{unit:u,desc:p.station+t});
 const incomplete=rows.filter(r=>r[field]==null);
 $("climateNote").innerHTML=`<div class="note">单位为${u}。${ref?`1991–2020 年常值为 ${fmt(p[ref])} ${u}。`:""}单站观测仅反映站点周边。${incomplete.length?"原表质量标记导致缺值，详见 CSV。":""}<br>${link(JP.sources[rows[0].source].url,"日本气象厅年表")}　${download("jp_climate.csv","实测与质量标记")}</div>`
}
$("weather").onchange=$("pref").onchange=showPref;showPref();
selectMenu($("nature"),["湖泊","河流","山地"].map(n=>[n,n]),"河流");
function nature(){
 const k=$("nature").value,records=PHYSICAL.filter(r=>r.category===k);
 const t=k==="河流"?"2025 年 4 月 30 日，流域面积至少 1,500 平方公里的一级河川水系":k==="湖泊"?"2026 年 4 月 1 日，面积至少 10 平方公里的湖泊":"海拔不低于 3,000 米的主要山地，按年鉴列出";
 $("natTable").innerHTML=`<div class="controls note">${t} · ${records.length} 项　${link(JP.sources[records[0].source].url,"原表")}　${download("jp_physical.csv","完整 CSV")}</div><div class="table" tabindex="0"><table><thead><tr><th>日文名称</th><th>英文名称</th>${k==="山地"?"<th>海拔 m</th>":"<th>面积 km²</th>"}${k==="河流"?"<th>干流 km</th>":""}</tr></thead><tbody>${records.map(r=>`<tr><th scope="row">${esc(r.ja)}</th><td>${esc(r.en)}</td><td>${fmt(r.elevation_m??r.area_km2)}</td>${k==="河流"?`<td>${fmt(r.length_km)}</td>`:""}</tr>`).join("")}</tbody></table></div>`
}
$("nature").onchange=nature;nature();
const nr={people:"总人数",homes:"总户数",built_people:"建造型人数",leased_people:"租赁型人数",public_people:"公营住宅人数"};
selectMenu($("notoPick"),Object.entries(nr),"people");
function recovery(id,list,key,unit,desc,text,url,file){
 const val=list.filter(r=>Number.isFinite(r[key])),last=val.at(-1),peak=val.reduce((a,b)=>a[key]>=b[key]?a:b);
 const ticks=list.map(o=>[o.month.slice(2).replace("-","/"),o[key]]);
 $(id).innerHTML=`<div class="footnums"><div><small>${peak.month}　最高观测</small><strong>${fmt(peak[key])} ${unit}</strong></div><div><small>${last.month}　最新观测</small><strong>${fmt(last[key])} ${unit}</strong></div></div>${chart(ticks,{unit,labels:false,desc,height:176,bar:true})}<p class="note">${text}<br>${link(JP.sources[url].url,"原始资料")}　${download(file,"年度与月份 CSV")}</p>`
}
$("notoPick").onchange=()=>{const k=$("notoPick").value;recovery("notoPlot",RECOVERY.noto,k,k==="homes"?"户":"人","石川县"+nr[k],"逐月观察，横轴以年后两位和月份标注。2024 年 1 月分项未列，住宅户数和人数的峰值月份不同。","noto.pdf","jp_noto_rehousing.csv")};
$("notoPick").onchange();
recovery("eastPlot",RECOVERY.east,"people","人","避难人数约数","横轴按观测顺序等距排列，间隔不等。首期为震后第 3 天六县的估计，后续采用复兴厅各期约数。","rehab.pdf","jp_evacuation.csv");
$("caseList").innerHTML=RECOVERY.cases.map(c=>`<article><time>${esc(c.date)}</time><h3>${esc(c.title)}</h3><p>${esc(c.text)}</p>${c.sources.map(k=>link(JP.sources[k].url,JP.sources[k].org+" · "+JP.sources[k].title)).join("　")}</article>`).join("");

