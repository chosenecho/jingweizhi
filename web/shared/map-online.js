(function(root){
 "use strict";
 const MAX_LAT=85.05112878, SIZE=256;
 const defaults={
  gibs:{
   label:"NASA Terra 真彩色影像（2024-05-03）",
   url:"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/MODIS_Terra_CorrectedReflectance_TrueColor/default/2024-05-03/GoogleMapsCompatible_Level9/{z}/{y}/{x}.jpg",
   minZoom:0,maxZoom:9,attribution:"NASA GIBS / ESDIS · Terra MODIS",
   date:"影像日 2024-05-03，云层与缺测可能遮挡地表。区域尺度，放大不增加影像细节",
   licenseUrl:"https://nasa-gibs.github.io/gibs-api-docs/#data-use-guidance-and-acknowledgements",
   termsUrl:"https://nasa-gibs.github.io/gibs-api-docs/access-basics/"
  },
  osm:{label:"OpenStreetMap 街道底图",url:"https://tile.openstreetmap.org/{z}/{x}/{y}.png",minZoom:0,maxZoom:19,attribution:"© OpenStreetMap contributors",licenseUrl:"https://www.openstreetmap.org/copyright",termsUrl:"https://operations.osmfoundation.org/policies/tiles/",date:"地图数据持续更新，具体日期未提供"}

 };
 function mercator(lon,lat){lat=Math.max(-MAX_LAT,Math.min(MAX_LAT,lat));return [(lon+180)/360,(1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2]}
 function longitude(x){return x*360-180}
 function latitude(y){return Math.atan(Math.sinh(Math.PI*(1-2*y)))*180/Math.PI}
 function triangle(ctx,img,source,dest){
  const [a,b,c]=source,[p,q,r]=dest,det=a[0]*(b[1]-c[1])+b[0]*(c[1]-a[1])+c[0]*(a[1]-b[1]);if(!det||dest.some(v=>!v||!v.every(Number.isFinite)))return;
  const coefficients=axis=>[(p[axis]*(b[1]-c[1])+q[axis]*(c[1]-a[1])+r[axis]*(a[1]-b[1]))/det,(p[axis]*(c[0]-b[0])+q[axis]*(a[0]-c[0])+r[axis]*(b[0]-a[0]))/det,(p[axis]*(b[0]*c[1]-c[0]*b[1])+q[axis]*(c[0]*a[1]-a[0]*c[1])+r[axis]*(a[0]*b[1]-b[0]*a[1]))/det];
  const x=coefficients(0),y=coefficients(1);ctx.save();ctx.beginPath();ctx.moveTo(...p);ctx.lineTo(...q);ctx.lineTo(...r);ctx.closePath();ctx.clip();ctx.transform(x[0],y[0],x[1],y[1],x[2],y[2]);ctx.drawImage(img,0,0,SIZE,SIZE);ctx.restore();
 }
 function create(options={}){
  const providers={...defaults},protocol=options.protocol||root.location?.protocol||"";
  function configureImagery(config){
   if(!config||config.authorized!==true)throw Error("请确认已获授权，且条款允许当前访问方式、署名、额度与 CORS 设置。");
   const url=String(config.url||"").trim();let parsed;try{parsed=new URL(url)}catch{throw Error("影像地址必须是有效 HTTPS XYZ 模板。")}
   if(parsed.protocol!=="https:"||parsed.username||parsed.password||!["{z}","{x}","{y}"].every(t=>url.includes(t)))throw Error("影像地址必须为 HTTPS，包含 {z}、{x}、{y}，且不能包含用户名密码。");
   if(!config.attribution?.trim()||!config.date?.trim())throw Error("须提供署名及影像日期，日期未知时明确填写未知。");
   for(const key of ["licenseUrl","termsUrl"]){let link;try{link=new URL(config[key])}catch{throw Error("须提供有效 HTTPS 许可与条款链接。")}if(link.protocol!=="https:")throw Error("许可与条款链接须使用 HTTPS。")}
   if(active==="imagery")setProvider(null);
   providers.imagery={label:"已授权自定义影像",url,minZoom:0,maxZoom:Math.min(22,Math.max(0,Number.isInteger(config.maxZoom)?config.maxZoom:19)),attribution:config.attribution.trim(),date:config.date.trim(),licenseUrl:config.licenseUrl,termsUrl:config.termsUrl};
   if(notifyStatus)notifyStatus();
  }
  const getImage=options.imageFactory||(()=>new Image()),requestRedraw=options.requestRedraw||(()=>{}),notify=options.onStatus||(()=>{}),timeout=options.timeout||12000,maxTiles=options.maxTiles||48;
  let notifyStatus=null,active=null,epoch=0,cache=new Map(),status="在线底图已关闭，使用离线底图。";
  function say(message){if(message!==status){status=message;notify(message);if(notifyStatus)notifyStatus()}}
  function setProvider(id){if(id!==null&&!Object.hasOwn(providers,id))throw Error("未知在线底图");if(id==="osm"&&!["http:","https:"].includes(protocol)){setProvider(null);say("OSM 在线底图仅支持 HTTP/HTTPS 网页及有效 Referer，本地文件使用离线底图。");return false}epoch++;for(const item of cache.values()){clearTimeout(item.timer);item.image.onload=item.image.onerror=null;item.image.src=""}cache=new Map();active=id;notifyStatus?.();say(id?"正在加载在线底图，失败时保留离线底图。":"在线底图已关闭，使用离线底图。");requestRedraw();return true}
  function tile(z,x,y){const n=2**z,wrapped=((x%n)+n)%n,key=[z,wrapped,y].join("/");if(cache.has(key))return cache.get(key);const image=getImage(),item={image,state:"loading"},version=epoch;cache.set(key,item);function finish(ok){if(version!==epoch||item.state!=="loading")return;clearTimeout(item.timer);item.state=ok?"ready":"error";if(!ok)say("在线底图加载失败或超时，显示离线底图。检查网络、服务条款及额度后可关闭并重新开启。");requestRedraw()};image.crossOrigin="anonymous";image.referrerPolicy="strict-origin-when-cross-origin";image.onload=()=>finish(true);image.onerror=()=>finish(false);item.timer=setTimeout(()=>finish(false),timeout);image.src=providers[active].url.replace("{z}",z).replace("{x}",wrapped).replace("{y}",y);return item}
  // project and invert use CSS pixels and WGS84 [longitude,latitude]. Draw after the offline base.
  function draw(ctx,view){if(!active)return;const {width,height,project,invert}=view;if(!(width>0&&height>0)||typeof project!=="function"||typeof invert!=="function")return;
   const center=invert([width/2,height/2]);if(!center||!center.every(Number.isFinite)||Math.abs(center[1])>MAX_LAT){say("该视野超出在线瓦片范围，显示离线底图。");return}
   const centerM=mercator(...center), probe=project([center[0]+0.01,center[1]]),origin=project(center);if(!probe||!origin||![...probe,...origin].every(Number.isFinite))return;const pixels=Math.hypot(probe[0]-origin[0],probe[1]-origin[1]);if(!pixels)return;
   const p=providers[active],z=Math.max(p.minZoom,Math.min(p.maxZoom,Math.round(Math.log2(pixels*360/(0.01*SIZE))))),n=2**z,points=[];
   for(let iy=0;iy<=4;iy++)for(let ix=0;ix<=4;ix++){const ll=invert([width*ix/4,height*iy/4]);if(!ll||!ll.every(Number.isFinite)||Math.abs(ll[1])>MAX_LAT)continue;const m=mercator(...ll);m[0]+=Math.round(centerM[0]-m[0]);points.push(m)}
   if(!points.length)return;let xmin=Math.floor(Math.min(...points.map(a=>a[0]))*n),xmax=Math.floor(Math.max(...points.map(a=>a[0]))*n),ymin=Math.max(0,Math.floor(Math.min(...points.map(a=>a[1]))*n)),ymax=Math.min(n-1,Math.floor(Math.max(...points.map(a=>a[1]))*n));
   if((xmax-xmin+1)*(ymax-ymin+1)>maxTiles){say("当前视野在线瓦片过多，使用离线底图，请放大后重试。");return}
   let failed=false,loading=false,drawn=0;const used=new Set();
   for(let y=ymin;y<=ymax;y++)for(let x=xmin;x<=xmax;x++){const wrapped=((x%n)+n)%n,key=[z,wrapped,y].join("/");used.add(key);const t=tile(z,x,y);if(t.state!=="ready"){failed ||=t.state==="error";loading ||=t.state==="loading";continue}drawn++;
    // Subdivision approximates the reprojection for each tile, including non-Mercator maps.
    const steps=4;for(let row=0;row<steps;row++)for(let col=0;col<steps;col++){const sx=col*SIZE/steps,sy=row*SIZE/steps,ex=(col+1)*SIZE/steps,ey=(row+1)*SIZE/steps;const point=(u,v)=>{let lon=longitude((x+u/SIZE)/n);lon=((lon+180)%360+360)%360-180;return project([lon,latitude((y+v/SIZE)/n)])};const a=point(sx,sy),b=point(ex,sy),c=point(sx,ey),d=point(ex,ey);if(![a,b,c,d].every(v=>v&&v.every(Number.isFinite)))continue;if(Math.max(Math.abs(a[0]-b[0]),Math.abs(c[0]-d[0]))>width*1.5)continue;triangle(ctx,t.image,[[sx,sy],[ex,sy],[sx,ey]],[a,b,c]);triangle(ctx,t.image,[[ex,sy],[ex,ey],[sx,ey]],[b,d,c])}
   }
   for(const [key,item] of cache)if(!used.has(key)){clearTimeout(item.timer);item.image.onload=item.image.onerror=null;if(item.state==="loading")item.image.src="";cache.delete(key)}
   if(failed)say("部分在线瓦片不可用，缺失区域显示离线底图。");else if(loading)say("正在加载在线底图，尚未加载的区域显示离线底图。");else if(drawn)say("在线底图已加载。网络请求会向提供方透露 IP 地址及浏览的地图范围。")
  }
  function mount(container){
   const credit=document.createElement("a");
   credit.className="map-online-credit";credit.hidden=true;
   credit.target="_blank";credit.rel="noopener noreferrer";
   (document.getElementById("mapFrame")||container).append(credit);
   function updateCredit(){
    credit.hidden=!active;
    if(active){
     credit.textContent=providers[active].attribution;
     credit.href=providers[active].licenseUrl;
    }else{credit.removeAttribute("href");credit.textContent=""}
   }
   const wrap=document.createElement("div");wrap.className="map-online-controls";const label=document.createElement("label");label.textContent="在线底图 ";const select=document.createElement("select");for(const [id,name] of [["","关闭（离线底图）"],...Object.entries(providers).map(([k,v])=>[k,v.label])]){const option=document.createElement("option");option.value=id;option.textContent=name;select.append(option)}select.value=active||"";label.append(select);wrap.append(label);const privacy=document.createElement("p");privacy.textContent="开启后将向所选第三方服务发送当前视野的瓦片请求，服务商可获得 IP 地址和浏览范围。关闭后停止请求。OSM 不支持离线下载或预取，HTTP/HTTPS 网页需允许有效 Referer。";wrap.append(privacy);const note=document.createElement("p"),attribution=document.createElement("p");note.textContent=status;wrap.append(note,attribution);function update(){updateCredit();select.value=active||"";note.textContent=status;attribution.replaceChildren();if(active){const p=providers[active];attribution.append(document.createTextNode(`${p.attribution}。${p.date}。级别 ${p.minZoom}–${p.maxZoom}。 `));for(const [name,url] of [["许可与署名",p.licenseUrl],["使用条款",p.termsUrl]]){const a=document.createElement("a");a.href=url;a.target="_blank";a.rel="noopener noreferrer";a.textContent=name;attribution.append(a,document.createTextNode(" "))}}}const details=document.createElement("details"),summary=document.createElement("summary");summary.textContent="配置已获授权的 HTTPS XYZ 影像";details.append(summary);const fields={};for(const [key,text] of [["url","HTTPS XYZ 模板（可含公开客户端令牌）"],["attribution","提供方与完整署名"],["date","影像日期（未知请明确填写）"],["licenseUrl","HTTPS 许可链接"],["termsUrl","HTTPS 使用条款链接"]]){const l=document.createElement("label"),input=document.createElement("input");l.textContent=text;input.type="text";input.autocomplete="off";l.append(input);details.append(l);fields[key]=input}const consentLabel=document.createElement("label"),consent=document.createElement("input");consent.type="checkbox";consentLabel.append(consent,document.createTextNode("我已取得授权，并核实当前访问协议、CORS、额度和署名要求。"));details.append(consentLabel);const responsibility=document.createElement("p");responsibility.textContent="配置仅保留在本次页面内存中，不写入分享链接或本地存储。请求会将模板中的令牌发给提供方，请勿填写服务端密钥。访问、额度与许可责任由配置者确认。本地文件访问可能被服务商拒绝。";details.append(responsibility);const apply=document.createElement("button");apply.type="button";apply.textContent="应用并开启影像";apply.addEventListener("click",()=>{try{configureImagery({...Object.fromEntries(Object.entries(fields).map(([k,v])=>[k,v.value])),authorized:consent.checked});if(!Array.from(select.options).some(o=>o.value==="imagery")){const option=document.createElement("option");option.value="imagery";option.textContent="已授权自定义影像";select.append(option)}setProvider("imagery");fields.url.value="";update()}catch(error){say(error.message)}});details.append(apply);wrap.append(details);select.addEventListener("change",()=>{setProvider(select.value||null);update()});container.append(wrap);notifyStatus=update;update();return wrap}

  return {configureImagery,setProvider,draw,mount,getStatus:()=>status,getProvider:()=>active,dispose:()=>setProvider(null)}
 }
 const api={providers:defaults,create,mercator,longitude,latitude};if(typeof module!=="undefined"&&module.exports)module.exports=api;root.MapOnline=api;
})(globalThis);



