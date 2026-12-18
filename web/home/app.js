"use strict";
const status=document.getElementById("homeStatus");
const index=globalThis.strengthIndex||globalThis.STRENGTH_INDEX||{};
const indicators=Array.isArray(index)?index:(index.indicators||index.metrics||[]);
if(status){status.textContent=indicators.length?"当前可查询指标 "+indicators.length+" 项。数据来自本地冻结资料。":"当前资料已加载，可从上方入口浏览。";}

const mapKeys=["id","m","y","layers","layerOrder","country","object","q","spatial","bbox","mapCenter","mapZoom","mapProjection","preset","focus","position","recordYear","capacityMin","capacityMax","recordStatus","opacity","mapOrigin","baseLayers","layerOpacity","geometryRelation","mapAnchors"];
if(mapKeys.some(key=>new URLSearchParams(location.search).has(key)))location.replace("world.html"+location.search+location.hash);
