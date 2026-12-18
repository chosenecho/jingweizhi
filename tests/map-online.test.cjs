const test=require('node:test');
const assert=require('node:assert/strict');
const online=require('../web/shared/map-online.js');
const config={url:'https://example.test/{z}/{x}/{y}.png?token=public',attribution:'Example provider',date:'未知',licenseUrl:'https://example.test/license',termsUrl:'https://example.test/terms',authorized:true};
function fixture(protocol='https:'){const images=[],statuses=[];const layer=online.create({protocol,imageFactory:()=>{const img={};images.push(img);return img},onStatus:s=>statuses.push(s),timeout:10000});const noop=()=>{};const ctx={save:noop,restore:noop,beginPath:noop,moveTo:noop,lineTo:noop,closePath:noop,clip:noop,transform:noop,drawImage:noop};const view={width:256,height:256,project:([lon,lat])=>[(lon+180)*256/360,(90-lat)*256/180],invert:([x,y])=>[x*360/256-180,90-y*180/256]};return {images,statuses,layer,ctx,view}}
test('default offline and no Esri provider',()=>{const f=fixture();f.layer.draw(f.ctx,f.view);assert.equal(f.images.length,0);assert.equal(f.layer.getProvider(),null);assert.throws(()=>f.layer.setProvider('imagery'));assert.deepEqual(Object.keys(online.providers).sort(),['gibs','osm'])});
test('OSM is refused on file and other protocols',()=>{for(const protocol of ['file:','data:']){const f=fixture(protocol);assert.equal(f.layer.setProvider('osm'),false);f.layer.draw(f.ctx,f.view);assert.equal(f.images.length,0);assert.match(f.layer.getStatus(),/HTTP\/HTTPS/);assert.equal(f.layer.getProvider(),null)}});
test('OSM requests tiles on HTTP and HTTPS with referrer policy',()=>{for(const protocol of ['http:','https:']){const f=fixture(protocol);f.layer.setProvider('osm');f.layer.draw(f.ctx,f.view);assert.ok(f.images.length>0);assert.ok(f.images.every(i=>i.crossOrigin==='anonymous'&&i.referrerPolicy==='strict-origin-when-cross-origin'));f.images.forEach(i=>i.onload());f.layer.draw(f.ctx,f.view);assert.match(f.layer.getStatus(),/IP 地址/);f.layer.dispose()}});
test('custom imagery requires authorization, HTTPS, attribution and date',()=>{const f=fixture('file:');for(const bad of [{...config,authorized:false},{...config,url:'http://example.test/{z}/{x}/{y}'},{...config,url:'https://example.test/no-template'},{...config,attribution:''},{...config,date:''},{...config,termsUrl:'javascript:alert(1)'}])assert.throws(()=>f.layer.configureImagery(bad));f.layer.configureImagery(config);f.layer.setProvider('imagery');f.layer.draw(f.ctx,f.view);assert.ok(f.images[0].src.includes('token=public'));assert.ok(!f.layer.getStatus().includes('token'));f.images[0].onerror();f.layer.draw(f.ctx,f.view);assert.match(f.layer.getStatus(),/离线底图/);f.layer.dispose()});
test('mercator roundtrip works',()=>{const [x,y]=online.mercator(120,30);assert.ok(Math.abs(online.longitude(x)-120)<1e-8);assert.ok(Math.abs(online.latitude(y)-30)<1e-8)});

test('GIBS is opt-in, dated and bounded to its Web Mercator level',()=>{
 const f=fixture();
 assert.throws(()=>f.layer.setProvider('constructor'));
 f.layer.setProvider('gibs');f.layer.draw(f.ctx,f.view);
 assert.ok(f.images.length);
 for(const img of f.images)assert.match(img.src,/^https:\/\/gibs\.earthdata\.nasa\.gov\/wmts\/epsg3857\/best\/MODIS_Terra_CorrectedReflectance_TrueColor\/default\/2024-05-03\/GoogleMapsCompatible_Level9\/[0-9]\/\d+\/\d+\.jpg$/);
 f.layer.dispose();assert.ok(f.images.every(i=>!i.src));
});
