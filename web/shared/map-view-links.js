(function(root){
 'use strict';
 const keys=['layers','layerOrder','country','object','q','spatial','bbox','mapCenter','mapZoom','mapProjection','opacity','position','recordYear','capacityMin','capacityMax','recordStatus','mapOrigin'];
 keys.push('mapAnchors','baseLayers','layerOpacity','preset','geometryRelation','m','y');
 function state(search){
  const p=new URLSearchParams(search);
  const s=Object.fromEntries(keys.filter(k=>p.has(k)).map(k=>[k,p.get(k)]));
  // Secondary views own id. Preserve the map's independently selected country.
  if(p.has('mapId'))s.id=p.get('mapId');
  else if(p.has('id')&&(p.has('m')||p.has('layers')||p.has('preset')))s.id=p.get('id');
  return s;
 }
 function url(page,values={}){
  const p=new URLSearchParams();
  for(const [k,v] of Object.entries(values))if(v!=null&&(v!==''||k==='layers'))p.set(k,String(v));
  return page+'.html'+(p.size?'?'+p:'');
 }
 function canonicalId(index,id){
  return Object.hasOwn(index?.aliases||{},id)?index.aliases[id]:id;
 }
 function links(search,object){
  const s=state(search);
  if(object){s.object=canonicalId(root.MAP_PLATFORM_INDEX,object.id);s.country=object.country;s.layers=object.category}
  if(s.object)for(const k of ['q','spatial','bbox','position','recordYear','capacityMin','capacityMax','recordStatus'])delete s[k];
  const cross={...s,mapId:s.id,id:s.country||s.id};
  return {map:url('world',s),globe:url('globe',cross),profile:url('profile',cross),
   directory:url('directory',{...cross,q:'',kind:object?.category,relation:'host'})};
 }
 // A separate return link preserves the full query without hiding the focused
 // object behind criteria from a different page. Only local map keys survive.
 function fromMap(search,object){
  const original=state(search);
  delete original.mapOrigin;
  if(object)original.object=object.id;
  const origin=new URLSearchParams(original).toString();
  return links(new URLSearchParams({...original,mapOrigin:origin}),object);
 }
 function returnURL(search){
  const raw=new URLSearchParams(search).get('mapOrigin');
  if(!raw)return null;
  const original=state(raw);
  delete original.mapOrigin;
  if(!Object.hasOwn(original,'layers')&&!original.preset)return null;
  return url('world',original);
 }
 function appendReturn(parent){
  const href=returnURL(location.search);
  if(!href)return;
  const a=document.createElement('a');
  a.className='btn';a.href=href;a.textContent='恢复二维地图原筛选';
  parent.append(a);
 }
 async function loadObject(index,id,country,category,load){
  if(!id||!index)return null;
  const target=canonicalId(index,id),categories=category?category.split(','):[];
  if(target!==id&&categories.length)categories.push('科研组织');
  const chunks=index.chunks.filter(c=>(!country||c.countries.includes(country))&&
   (!categories.length||categories.some(k=>c.categories.includes(k))));
  for(const chunk of chunks){
   const rows=await load(chunk);
   const found=rows.find(o=>o.id===target);
   if(found)return found;
  }
  return null;
 }
 function restoreRows(rows){
  for(const row of rows){
   // Coordinate provenance is present even when null on original directory rows.
   if(row.properties && Object.hasOwn(row.properties,'coordinate_provenance')){
    Object.assign(row.properties,root.MAP_PLATFORM_INDEX?.sources?.[row.properties.source_id]?.defaults||{});
    if(!Object.hasOwn(row,'status'))row.status=null;
    if(!Object.hasOwn(row,'observations'))row.observations=[];
   }
  }
  return rows;
 }
 const pending=new Map();
 function scriptLoader(chunk){
  const cache=root.MAP_PLATFORM_CHUNKS||(root.MAP_PLATFORM_CHUNKS={});
  if(cache[chunk.key])return Promise.resolve(restoreRows(cache[chunk.key]));
  if(pending.has(chunk.key))return pending.get(chunk.key);
  const work=new Promise((resolve,reject)=>{
   if(!/^[-a-zA-Z0-9_./]+[.]js$/.test(chunk.file)||chunk.file.includes('..')||chunk.file.startsWith('/'))return reject(Error('分片路径无效'));
   const s=document.createElement('script');
   const timer=setTimeout(()=>finish(Error('分片加载超时')),30000);
   function finish(err){
    clearTimeout(timer);s.remove();
    if(err)reject(err);
    else if(cache[chunk.key])resolve(restoreRows(cache[chunk.key]));
    else reject(Error('分片未提供对象'));
   }
   s.onload=()=>finish();s.onerror=()=>finish(Error('分片加载失败'));s.src=chunk.file;document.head.append(s);
  }).finally(()=>pending.delete(chunk.key));
  pending.set(chunk.key,work);
  return work;
 }
 function facts(parent,o){
  const panel=document.createElement('div');
  panel.dataset.mapObject=o.id;panel.style.overflowWrap='anywhere';parent.append(panel);
  function add(tag,text){
   const el=document.createElement(tag);el.textContent=text;panel.append(el);return el;
  }
  add('h3',o.name);
  add('p',`对象 ID ${o.id} · 类别 ${o.category} · 国家或地区 ${o.country||'未注明'} · 记录状态 ${o.status??'未注明'}`);
  add('p',`来源 ${o.source||'未注明'} · 资料日期 ${o.date||'未注明'} · 位置精度 ${o.precision||'未注明'}`);
  add('p',`${o.geometry?o.geometry.type+' 定位锚点':'坐标'} ${o.coordinates?o.coordinates.join(', '):'未提供坐标，无法定位'}`);
  function sourceLink(label,href){
   if(!href)return;
   let parsed;try{parsed=new URL(href)}catch{return}
   if(!['https:','http:'].includes(parsed.protocol))return;
   const a=add('a',label);a.href=parsed.href;a.target='_blank';a.rel='noopener noreferrer';
  }
  sourceLink('查看原始来源',o.source_url);
  for(const obs of o.observations||[]){
   add('p',`${obs.key} ${obs.value??'未注明'} ${obs.unit||''} · 观测日期 ${obs.date||'未知'} · 来源版本 ${obs.source_date||'未注明'}。 ${obs.notes||''}`);
   sourceLink('观测来源',obs.source?.url);
  }
  for(const r of root.MAP_PLATFORM_INDEX?.relations||[])if(r.object_id===o.id)
   add('p',`${r.type} · ${r.country}${r.host?(r.type==='货物出口'?' → 目的地 ':' → 所在方 ')+r.host:''} · ${r.date||'日期未注明'}${r.historical?' · 历史资料':''} · ${r.detail}`);
  const props=add('details',''),heading=document.createElement('summary');
  heading.textContent='原始属性与来源记录';props.append(heading);
  for(const [key,value] of Object.entries(o.properties||{})){
   const line=document.createElement('p');
   line.textContent=key+' '+(value==null?'未注明':typeof value==='object'?JSON.stringify(value):value);
   props.append(line);
  }
  return panel;
 }
 function navigation(parent,hrefs,exclude){
  for(const [key,label] of Object.entries({map:'二维地图',globe:'三维地球',profile:'国家档案',directory:'目录记录'})){
   if(key===exclude)continue;
   const a=document.createElement('a');
   a.className='btn';a.href=hrefs[key];a.textContent=exclude==='directory'&&key==='map'?'返回二维地图':label;
   a.dataset.mapView=key;parent.append(a);
  }
 }
 const api={navigation,facts,canonicalId,restoreRows,state,url,links,fromMap,returnURL,appendReturn,loadObject,scriptLoader};if(typeof module!=='undefined'&&module.exports)module.exports=api;root.MapViewLinks=api;
})(globalThis);
