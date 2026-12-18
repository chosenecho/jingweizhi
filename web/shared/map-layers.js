/* Shared layer definitions and screen-space symbol layout. No DOM dependency. */
(function(root){
 "use strict";
 const baseLayers=[
  ["metric","国家指标填色","已收录国家和地区 · 指标年份与来源见地图下方",100],
  ["relief","地形阴影","全球 · NOAA ETOPO 2022 · 高程起伏示意",100],
  ["night","夜间灯光","NASA Earth Observatory · Black Marble 2016 · 0.1° 灰度合成图 · 16× 起，深蓝至暖白表示由暗至亮",86],
  ["population","人口格网","WorldPop 2025 · 每格估计人数 · 全球项目范围 15 角分，日本 30 角秒 · 256× 起",72],
  ["roads","公路","全球概略 · Natural Earth · 8.92 MiB",100],
  ["railroads","铁路","全球概略 · Natural Earth · 4.25 MiB",100],
  ["local","城市底图","日本 · 市区町村界、河湖、高速公路、2025 年客运铁路与站段中点 · 256× 起",90],
  ["labels","地名与对象标签","地图对象及城市底图 · 放大后按空间自动避让",100]
 ].map(([id,label,note,opacity])=>({id,label,note,opacity}));
 const presets=[
  ["physical","基础地理",/行政区|湖泊|河流|山脉|水域|气候|土地利用/,"AG.LND.TOTL.K2",["relief","local"]],
  ["population","人口与城市",/城市|城区|行政区/,"SP.POP.TOTL",["population","local"]],
  ["night","夜间灯光与城市",/城市|城区/,"EN.POP.DNST",["night"]],
  ["economy","经济与贸易",/城市|港口|金融|贸易|地区经济/,"NY.GDP.MKTP.CD",["roads"]],
  ["industry","工业分布",/工业区|生产设施|工厂/,"NV.IND.MANF.CD",["roads","railroads","local"]],
  ["science","科研机构",/科研|大学|数字通信|科技产业/,"GB.XPD.RSDV.GD.ZS",["local"]],
  ["military","军事设施",/军事基地|军事院校|训练场|国防支出|军工|军贸/,"ESTAT.COFOG2",[]],
  ["energy","能源设施",/能源|矿产|炼化/,"EMBER.GEN.TWH",["relief"]],
  ["agriculture","农业与水资源",/农业|河流|湖泊|耕地|水资源/,"AG.LND.ARBL.ZS",["relief"]],
  ["digital","数字通信",/数字通信|城市/,"IT.NET.BBND.P2",[]],
  ["technology","科技产业",/工业区|科研中心|科技产业/,"NV.MNF.TECH.ZS.UN",["roads"]],
  ["water","水资源",/湖泊|河流/,"ER.H2O.INTR.PC",["relief"]],
  ["transport","交通设施",/机场|港口|航道/,"IS.RRS.TOTL.KM",["roads","railroads","local"]],
  ["links","对外联系",/国际组织|军贸|联盟|驻军|贸易/,"NE.TRD.GNFS.ZS",[]],
  ["urban","城市综合",/城市|城区|工业区|港口|机场|能源设施|铁路区段/,"EN.POP.DNST",["relief","population","roads","railroads","local"]]
 ].map(([id,label,pattern,metric,extra])=>({id,label,pattern,metric,base:["metric",...extra,"labels"]}));
 const defaultBase=["metric","labels"];
 function settings(params,categories){
  const preset=presets.find(p=>p.id===params.get("preset"));
  const allowed=new Set(baseLayers.map(b=>b.id));
  const requested=params.has("baseLayers")?params.get("baseLayers").split(","):preset?.base||defaultBase;
  const enabled=new Set(requested.filter(id=>allowed.has(id)));
  const opacity=Object.fromEntries(baseLayers.map(b=>[b.id,b.opacity]));
  let raw;try{raw=JSON.parse(params.get("layerOpacity"))}catch{}
  for(const id of [...allowed,...categories.map(c=>c.id)]){
   if(Object.hasOwn(raw||{},id)&&Number.isFinite(raw[id])&&raw[id]>=0&&raw[id]<=100)opacity[id]=raw[id];
  }
  return {preset,enabled,opacity};
 }
 function group(id){
  if(/港口|机场|铁路|公路|交通|航道/.test(id))return "基础设施";
  if(/军工/.test(id))return "军事 · 国防工业";
  if(/城市|城区/.test(id))return "人口";
  return presets.find(p=>p.pattern.test(id))?.label||"其他";
 }
 function scale(zoom){
  return zoom<16?{cell:52,label:"全球"}:zoom<256?{cell:38,label:"区域"}:zoom<1800?{cell:28,label:"城市"}:{cell:18,label:"近景"};
 }
 // Resolve collisions after aggregating each category separately. Preserve the
 // original anchor for leader lines and retain every ID, including overflow.
 function place(cells,width,height,obstacles=[]){
  const bins=new Map(),hits=[],stride=Math.ceil(width/40)+3;
  const key=(x,y)=>(Math.floor(y/40)+1)*stride+Math.floor(x/40)+1;
  function nearby(x,y){
   const list=[],center=key(x,y);
   for(let row=-1;row<=1;row++)for(let col=-1;col<=1;col++){
    const items=bins.get(center+row*stride+col);if(items)list.push(...items);
   }
   return list;
  }
  for(const cell of cells){
   const {x:ax,y:ay}=cell;
   const r=cell.count>1?15:cell.selected?8:5;
   let placed=false,nearest=null,dist=Infinity;
   for(let attempt=0;attempt<17;attempt++){
    const angle=attempt*Math.PI/4+(attempt>8?.39:0),offset=!attempt?0:attempt<=8?23:40;
    const x=Math.min(width-r-2,Math.max(r+2,ax+offset*Math.cos(angle)));
    const y=Math.min(height-r-2,Math.max(r+2,ay+offset*Math.sin(angle)));
    if(obstacles.some(b=>x+r+2>b.x&&x-r-2<b.x+b.width&&y+r+2>b.y&&y-r-2<b.y+b.height))continue;
    const neighbors=nearby(x,y);
    let free=true;
    for(const other of neighbors){
     if((other.x-x)**2+(other.y-y)**2<(other.radius+r+3)**2)free=false;
     const d=(other.x-ax)**2+(other.y-ay)**2;
     if(d<dist&&!other.selected&&other.radius>=15){nearest=other;dist=d}
    }
    if(!free)continue;
    const hit={...cell,x,y,ax,ay,radius:r};
    const id=key(x,y);if(!bins.has(id))bins.set(id,[]);
    bins.get(id).push(hit);hits.push(hit);placed=true;break;
   }
   if(!placed){
    if(nearest){
     nearest.count+=cell.count;
     for(const m of cell.members)nearest.members.push(m);
     nearest.object=null;
    }
    // Otherwise leave the symbol in the list instead of obscuring controls.
   }
  }
  return hits;
 }
 function polygonWinding(geometry,sphericalArea){
  // d3 uses clockwise exteriors for small polygons. Keep RFC 7946 data intact.
  if(!/Polygon$/.test(geometry.type))return geometry;
  const normalize=rings=>rings.map((r,i)=>
   (sphericalArea({type:"Polygon",coordinates:[r]})>2*Math.PI)!==(i>0)?r.slice().reverse():r);
  return {type:geometry.type,coordinates:geometry.type==="Polygon"?normalize(geometry.coordinates):geometry.coordinates.map(normalize)};
 }
 const api=Object.freeze({baseLayers,presets,settings,group,scale,place,polygonWinding});
 if(typeof module!=="undefined")module.exports=api;
 root.MapLayers=api;
})(globalThis);
