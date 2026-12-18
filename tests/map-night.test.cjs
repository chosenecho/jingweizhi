const test=require('node:test');
const assert=require('node:assert/strict');
require('../web/home/map-detail.js');
const raster=require('../web/shared/map-raster-ui.js');
const layers=require('../web/shared/map-layers.js');

test('night preset is an independently adjustable visual layer only',()=>{
 const p=new URLSearchParams({preset:'night',layerOpacity:'{"night":0}'});
 const state=layers.settings(p,[]);
 assert.ok(state.enabled.has('night'));
 assert.equal(state.opacity.night,0);
 assert.ok(!layers.settings(new URLSearchParams(),[]).enabled.has('night'));
 assert.throws(()=>raster.summarize([],{type:'bounds',bounds:[-5,0,5,5]},'display_gray',{}),/量纲/);
});

test('night draws both black and white and skips missing image cells',()=>{
 const colors=[];
 const ctx={save(){},restore(){},beginPath(){},moveTo(){},lineTo(){},closePath(){},fill(){colors.push(this.fillStyle)}};
 const bounds=[20,10,20.3,10.1],status={};
 globalThis.document={getElementById:()=>status};
 globalThis.MAP_RASTER_INDEX={datasets:[{id:'night',source:'NASA',chunks:[{key:'night-0-0',file:'map-raster-night-0-0.js',bounds}]}]};
 globalThis.MAP_RASTER_TILES={'night-0-0':{width:3,height:1,west:20,north:10.1,dx:.1,dy:-.1,values:[0,null,255]}};
 const view={bounds,enabled:new Set(['night']),opacity:{night:67},project:p=>p,zoom:15};
 MapDetail.draw(ctx,view);
 assert.equal(colors.length,0);
 MapDetail.draw(ctx,{...view,zoom:16});
 assert.equal(ctx.globalAlpha,.67);
 assert.deepEqual(colors,['rgb(17,29,57)','rgb(255,246,190)']);
 assert.match(status.textContent,/NASA/);
});
