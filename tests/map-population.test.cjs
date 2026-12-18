const test=require('node:test');
const assert=require('node:assert/strict');
require('../web/home/map-detail.js');
const raster=require('../web/shared/map-raster-ui.js');
const spatial=require('../web/shared/map-spatial.js');
const {populationValue,visibleChunks}=globalThis.MapDetail;

test('world totals are queried once while detailed Japan replaces only its own contribution',()=>{
 const tile={width:3,height:1,west:130,north:35,dx:.25,dy:-.25,
  values:[50,70,null],contributions:[3,7,0],withoutJapan:{0:null,1:15}};
 assert.equal(populationValue(tile,0,true),null);
 assert.equal(populationValue(tile,1,true),15);
 assert.equal(populationValue(tile,1,false),70);
 const q={type:'bounds',bounds:[130,34,131,35]};
 assert.deepEqual(raster.summarize([tile],q,'population_per_cell',spatial),
  {selected:3,valid:2,missing:1,sourceValid:10,value:120});
 const ocean={type:'bounds',bounds:[130.5,34,131,35]};
 assert.equal(raster.summarize([tile],ocean,'population_per_cell',spatial).value,null);
});

test('only visible Japanese detail tiles load, including when Seoul is in the Japan extent',()=>{
 const jp={chunks:[{bounds:[122,20,154,46],visible:null},
  {bounds:[122,20,154,46],visible:[139,35,140,36]}]};
 assert.equal(visibleChunks(jp,[126,37,128,38]).length,0);
 assert.equal(visibleChunks(jp,[139,35,140,36]).length,1);
 const world={chunks:[{bounds:[-180,-60,-148,84]},{bounds:[172,-60,180,84]}]};
 assert.equal(visibleChunks(world,[179,-20,-179,20]).length,2);
});
