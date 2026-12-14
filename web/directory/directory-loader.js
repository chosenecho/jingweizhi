"use strict";
globalThis.DIRECTORY_CHUNKS=Object.create(null);
const directoryPending=new Map();
function loadDirectoryChunk(chunk){
 if(globalThis.DIRECTORY_CHUNKS[chunk.key])return Promise.resolve();
 if(directoryPending.has(chunk.key))return directoryPending.get(chunk.key);
 const promise=new Promise((resolve,reject)=>{
  const script=document.createElement('script');script.src=chunk.file;
  script.onload=()=>{if(!globalThis.DIRECTORY_CHUNKS[chunk.key])reject(new Error(chunk.file));else resolve()};
  script.onerror=()=>reject(new Error(chunk.file));
  document.head.append(script);
 }).finally(()=>directoryPending.delete(chunk.key));
 directoryPending.set(chunk.key,promise);return promise;
}
async function loadDirectory(country,source){
 const chunks=DIRECTORY_INDEX.chunks.filter(c=>(!country||c.countries.includes(country))&&(!source||source==='supplement'||c.sources.includes(source)));
 if(source==='supplement')return [];
 // Limit concurrent file/network loads while preserving complete-filter export semantics.
 let cursor=0;
 await Promise.all(Array.from({length:Math.min(6,chunks.length)},async()=>{while(cursor<chunks.length)await loadDirectoryChunk(chunks[cursor++])}));
 return chunks.flatMap(c=>globalThis.DIRECTORY_CHUNKS[c.key]).sort((a,b)=>a[0]-b[0]).map(entry=>entry[1]);
}

