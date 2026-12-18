/* Local context overlays. Their viewport cache is independent of the object
 * query and never participates in counts, exports or geometry predicates. */
(function(root){
 "use strict";
 const cache=new Map(),errors=new Set(),pending=new Set();
 let local=null,projectionRef,paths;
 function intersects(a,b){return a[1]<=b[3]&&a[3]>=b[1]&&(b[0]<=b[2]?a[0]<=b[2]&&a[2]>=b[0]:a[0]<=b[2]||a[2]>=b[0])}
 function acquire(file,redraw){
  if(errors.has(file)||pending.has(file)||cache.has(file))return;
  pending.add(file);
  loadScript(file).then(()=>cache.set(file,true),()=>errors.add(file)).finally(()=>{pending.delete(file);redraw()});
 }
 function boundsOf(points,b=[180,90,-180,-90]){
  if(typeof points[0]==="number"){
   b[0]=Math.min(b[0],points[0]);b[1]=Math.min(b[1],points[1]);
   b[2]=Math.max(b[2],points[0]);b[3]=Math.max(b[3],points[1]);
  }else for(const part of points)boundsOf(part,b);
  return b;
 }
 function localGeometry(){
  const municipal=MUNICIPAL.features.map(f=>({geometry:f.geometry,name:f.properties.name,
   anchor:PLACES.anchors[f.properties.code],bounds:boundsOf(f.geometry.coordinates)}));
  function features(data){return data.features.map(f=>({geometry:f.geometry,bounds:boundsOf(f.geometry.coordinates)}))}
  return [
   [municipal,"#255960",1.2,null],
   [features(LAKES),"#14647c",1,"#5faab9"],
   [features(RIVERS),"#16738f",1.6,null],
   [features(EXPRESSWAYS),"#ffce70",2.5,null],
   [TRAIN2025.lines.map(line=>({geometry:{type:"MultiLineString",coordinates:line[2]},bounds:boundsOf(line[2])})),"#ae4642",2,null]
  ];
 }
 const populationColors=["#ffffcd","#fee391","#fec44f","#ec7014","#cc4c02","#8c2d04"];
 const localFiles=["municipal.js","place-labels.js","lakes.js","rivers.js","highways.js","rail2025.js"];
 function populationValue(tile,index,detail){
  if(detail&&tile.withoutJapan&&Object.hasOwn(tile.withoutJapan,index))return tile.withoutJapan[index];
  return tile.values[index];
 }
 function visibleChunks(dataset,bounds){
  return dataset.chunks.filter(t=>t.visible!==null&&intersects(t.visible||t.bounds,bounds));
 }
 const nightColors=Array.from({length:256},(_,i)=>{
  const t=Math.sqrt(i/255);
  return "rgb("+[17+238*Math.min(1,t*1.6),29+217*t,57+133*t*t].map(Math.round).join(",")+")";
 });
 function drawGrid(c,tile,view,detail,night=false){
  const {west,north,dx,dy,width,height,values}=tile;
  let b=view.bounds;
  if(b[0]>b[2])b=west>=0?[b[0],b[1],180,b[3]]:[-180,b[1],b[2],b[3]];
  const col0=Math.max(0,Math.floor((b[0]-west)/dx)),col1=Math.min(width,Math.ceil((b[2]-west)/dx));
  const row0=Math.max(0,Math.floor((b[3]-north)/dy)),row1=Math.min(height,Math.ceil((b[1]-north)/dy));
  for(let r=row0;r<row1;r++)for(let col=col0;col<col1;col++){
   const n=populationValue(tile,r*width+col,detail);if(!Number.isFinite(n))continue;
   c.fillStyle=night?nightColors[n]:populationColors[n<1?0:n<10?1:n<100?2:n<1000?3:n<10000?4:5];
   // Keep each cell on its own side of the projection seam (including Pacific view).
   const x=west+col*dx+1e-10,x1=west+(col+1)*dx-1e-10,y=north+r*dy;
   c.beginPath();c.moveTo(...view.project([x,y]));c.lineTo(...view.project([x1,y]));
   c.lineTo(...view.project([x1,y+dy]));c.lineTo(...view.project([x,y+dy]));c.closePath();c.fill();
  }
 }
 function draw(c,view){
  const {zoom,enabled,opacity,bounds,project,redraw}=view;
  const labels=[],status=[],needed=[];
  const relevant=enabled.has("local")||enabled.has("population");
  // A frame can run between the raster index and its separate UI helper script.
  const populationReady=root.MAP_RASTER_INDEX&&root.MapRaster;
  if(document.readyState==="loading"&&((enabled.has("night")&&!root.MAP_RASTER_INDEX)||(enabled.has("population")&&!populationReady))){
   document.addEventListener("DOMContentLoaded",redraw,{once:true});
  }
  const message=document.getElementById("localLayerStatus");
  const show=text=>{if(message.textContent!==text)message.textContent=text;message.hidden=!text};
  const japan=intersects([122,20,154,46],bounds);
  if(relevant&&zoom<256)status.push("人口格网和日本城市底图在 256× 起显示");
  c.save();
  if(enabled.has("night")){
   const night=root.MAP_RASTER_INDEX?.datasets.find(d=>d.id==="night");
   if(!night)status.push("夜间灯光索引缺失");
   else if(zoom<16)status.push("夜间灯光在 16× 起显示");
   else{
    c.globalAlpha=opacity.night/100;
    for(const chunk of visibleChunks(night,bounds)){
     if(!/^map-raster-night-\d+-\d+\.js$/.test(chunk.file))continue;
     const tile=root.MAP_RASTER_TILES?.[chunk.key];
     if(!tile){needed.push(chunk.file);continue}
     drawGrid(c,tile,view,false,true);
    }
    status.push(night.source+" · 0.1°，深蓝至暖白为图面灰度由低至高，透明处无数据。仅供观察，不能量化辐亮度或经济活动");
   }
  }
  if(zoom>=256&&enabled.has("population")&&!populationReady){
   status.push(document.readyState==="loading"?"正在载入人口格网模块…":"人口格网模块缺失");
  }else if(zoom>=256&&enabled.has("population")){
   const world=root.MAP_RASTER_INDEX?.datasets.find(d=>d.id==="population-world");
   const detail=root.MAP_RASTER_INDEX?.datasets.find(d=>d.id==="population-jpn");
   const labels=[];
   c.globalAlpha=opacity.population/100;
   for(const dataset of [world,detail]){
    if(!dataset)continue;
    const chunks=visibleChunks(dataset,bounds);
    for(const chunk of chunks){
     if(!/^map-raster-[-a-z0-9]+\.js$/.test(chunk.file))continue;
     const tile=root.MAP_RASTER_TILES?.[chunk.key];
     if(!tile){needed.push(chunk.file);continue}
     drawGrid(c,tile,view,Boolean(detail&&dataset===world));
    }
    if(chunks.length)labels.push(dataset.label+" · "+root.MapRaster.resolutionText(dataset.resolution));
   }
   status.push(labels.length?labels.join("、")+"。WorldPop 2025 · 每格估计人数，格网尺度不同，颜色不可直接比较。空白为无有效数据。":"此视图无人口格网");
  }
  if(zoom>=256&&enabled.has("local")&&!japan)status.push("城市详图限日本范围");
  if(zoom>=256&&enabled.has("local")&&japan){
   needed.push(...localFiles);
   if(localFiles.every(f=>cache.has(f))){
    local??=localGeometry();
    if(projectionRef!==project){paths=new WeakMap();projectionRef=project}
    c.globalAlpha=opacity.local/100;
    const path=d3.geoPath(project).digits(9);
    for(const [features,color,width,fill] of local){
     c.lineWidth=width/zoom;c.strokeStyle=color;
     for(const f of features){
      if(!intersects(f.bounds,bounds))continue;
      if(!paths.has(f))paths.set(f,new Path2D(path(MapLayers.polygonWinding(f.geometry,d3.geoArea))||""));
      const shape=paths.get(f);if(fill){c.fillStyle=fill;c.fill(shape,"evenodd")}c.stroke(shape);
      if(f.anchor&&opacity.local)labels.push({text:f.name,point:project(f.anchor),priority:7});
     }
    }
    if(zoom>=900&&opacity.local){
     const used=new Set(),named=new Set();
     for(const [name,,,lon,lat] of TRAIN2025.stations){
      if(!intersects([lon,lat,lon,lat],bounds)||used.has(name+lon+lat))continue;
      used.add(name+lon+lat);
      const point=project([lon,lat]);
      c.beginPath();c.arc(...point,2.8/zoom,0,Math.PI*2);c.fillStyle="white";c.fill();c.stroke();
      if(zoom>=1400&&!named.has(name)){
       named.add(name);labels.push({text:name+"駅",point,priority:4});
      }
     }
    }
    status.push("日本市区町村界 · 河湖 · 2025 高速公路与客运铁路，白点为站段中点");
   }
  }
  c.restore();
  for(const file of needed)if(pending.size<6)acquire(file,redraw);
  if(needed.some(f=>errors.has(f)))status.push("部分离线资源读取失败，请关闭再开启图层重试");
  if(needed.some(f=>pending.has(f)))status.push("正在载入本地分片…");
  show(status.join("。"));
  return labels;
 }
 root.MapDetail={draw,populationColors,populationValue,visibleChunks,retry:()=>errors.clear()};
})(globalThis);
