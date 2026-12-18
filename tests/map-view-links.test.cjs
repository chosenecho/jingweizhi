const assert=require('node:assert/strict');
const v=require('../web/shared/map-view-links.js');
(async()=>{
 const directoryRow={properties:{coordinate_provenance:null}};
 const explicit={properties:{coordinate_provenance:{}},status:'unknown',observations:[{value:0}]};
 const city={properties:{population:null}};
 const rows=v.restoreRows([directoryRow,explicit,city]);
 assert.deepEqual(rows[0],{properties:{coordinate_provenance:null},status:null,observations:[]});
 assert.equal(rows[1].status,'unknown');assert.equal(rows[1].observations[0].value,0);
 assert.deepEqual(rows[2],{properties:{population:null}});
 const obj={id:'x & 中',country:'JPN',category:'机场'};
 const first=v.links('?q=unrelated&spatial=%7B%7D&bbox=%5B0%2C0%2C1%2C1%5D&position=unlocated&recordYear=2024&capacityMin=2&recordStatus=active&layers=港口&mapCenter=12%2C34&mapZoom=3&mapProjection=mercator&opacity=80',obj);
 const p=href=>new URL(href,'file:///tmp/').searchParams;
 for(const href of Object.values(first)){const q=p(href);assert.equal(q.get('object'),obj.id);assert.equal(q.get('layers'),'机场');for(const k of ['q','spatial','bbox','position','recordYear','capacityMin','recordStatus'])assert.equal(q.has(k),false);assert.equal(q.get('mapZoom'),'3');assert.equal(q.get('mapCenter'),'12,34');assert.equal(q.get('opacity'),'80')}
 assert.equal(p(first.directory).get('id'),'JPN');
 for(const page of ['globe','profile','directory']){const back=v.links('?'+p(first[page]).toString(),obj);assert.equal(p(back.map).get('object'),obj.id);assert.equal(p(back.map).get('mapProjection'),'mercator');assert.equal(p(back.map).has('q'),false)}
 const original={layers:"机场,港口",country:"JPN",q:"中 & A",position:"located",recordYear:"2024",recordStatus:"已登记",capacityMin:"0",capacityMax:"20",spatial:'{"type":"radius","center":[140,35],"radiusKm":10}',opacity:"0",object:obj.id};
 Object.assign(original,{id:'FRA',m:'SP.POP.TOTL',y:'2020',baseLayers:'none',mapAnchors:'1',
   geometryRelation:'within',preset:'population',layerOpacity:'{"机场":0}',layerOrder:'港口,机场'});
 const hop=v.fromMap(new URLSearchParams({...original,token:"secret",mapOrigin:"stale"}),obj);
 for(const href of [hop.profile,hop.globe,hop.directory]){
  assert.equal(p(href).get('id'),'JPN');
  assert.equal(p(href).get('mapId'),'FRA');
  assert.equal(p(v.links(p(href),obj).map).get('id'),'FRA');
  const back=v.returnURL(p(href));
  assert.deepEqual(Object.fromEntries(p(back)),original);
  assert.equal(v.returnURL(p(v.links(p(href),obj).directory)),back);
  assert.ok(!href.includes("secret"));
 }
 assert.equal(v.returnURL("?mapOrigin=https://example.org/"),null);
 assert.equal(v.state('?id=JPN&object=x').id,undefined);let calls=0;
 const index={chunks:[{countries:['USA'],categories:['机场']},{countries:['JPN'],categories:['机场']}]};
 assert.equal(await v.loadObject(index,obj.id,'JPN','机场',async()=>{calls++;return [obj]}),obj);assert.equal(calls,1);
 assert.equal(await v.loadObject(index,'missing','JPN','机场',async()=>[]),null);
 await assert.rejects(v.loadObject(index,'x','JPN','机场',async()=>{throw Error('offline')}));
 const empty=v.fromMap('?layers=&baseLayers=none&preset=energy&id=DEU&m=x');
 assert.equal(p(v.returnURL(p(empty.profile))).get('layers'),'');
 assert.equal(p(empty.globe).get('layers'),'');
 globalThis.MAP_PLATFORM_INDEX={sources:{ror:{defaults:{version:'v12',license:'CC0'}}},aliases:{old:'new'},chunks:[{key:'hit',countries:['USA'],categories:['科研组织']}]};
 const cached={id:'new',properties:{source_id:'ror',coordinate_provenance:null}};
 const untouched={id:'city',properties:{source_id:'ror',license:'City license'}};
 globalThis.MAP_PLATFORM_CHUNKS={hit:[cached,untouched]};
 const found=await v.loadObject(MAP_PLATFORM_INDEX,'old','USA','科研组织',v.scriptLoader);
 assert.equal(found,cached);assert.equal(found.properties.version,'v12');assert.deepEqual(found.observations,[]);
 assert.equal(untouched.properties.license,'City license');assert.equal(untouched.properties.version,undefined);
 delete found.properties.version;
 await v.scriptLoader({key:'hit'});assert.equal(found.properties.version,'v12');
 assert.equal(v.canonicalId(MAP_PLATFORM_INDEX,'toString'),'toString');
 console.log('map-view-links tests passed');
})().catch(e=>{console.error(e);process.exitCode=1});
