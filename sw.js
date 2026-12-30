// 산길 동행 오프라인 저장: 인터넷 될 때 한 번 열면 앱·저장된 등산로를 휴대폰에 보관
const APP='sangil-app-v2',TILES='sangil-tiles-v1',MAX_TILES=3000;
const SHELL=['./','./index.html','./trails/index.json','./trails/info.json',
  'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css',
  'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js'];
async function cacheAll(){const c=await caches.open(APP);
  await Promise.all(SHELL.map(u=>c.add(new Request(u,{mode:u.startsWith('http')?'cors':'same-origin',cache:'reload'})).catch(()=>{})));
  try{const list=await (await c.match('./trails/index.json')).json();   // 저장된 산 등산로 전부 미리 보관
    for(const m of list){const u=`./trails/${m.id}.json`;if(!(await c.match(u)))await c.add(u).catch(()=>{})}}catch(e){}}
self.addEventListener('install',e=>{e.waitUntil(cacheAll().then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==APP&&k!==TILES).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
async function trimTiles(c){const ks=await c.keys();for(let i=0;i<ks.length-MAX_TILES;i++)await c.delete(ks[i])}
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);if(e.request.method!=='GET')return;
  if(u.hostname==='tile.openstreetmap.org'){ // 본 적 있는 지도 조각은 보관해 두고 인터넷 없을 때 사용
    e.respondWith(caches.open(TILES).then(async c=>{const hit=await c.match(e.request);if(hit)return hit;
      const r=await fetch(e.request);if(r.ok||r.type==='opaque'){c.put(e.request,r.clone());trimTiles(c)}return r}));return}
  if(u.origin===location.origin&&u.pathname.endsWith('/trails/index.json'))e.waitUntil(new Promise(r=>setTimeout(r,3000)).then(cacheAll));  // 새로 추가된 산도 보관
  if(u.origin===location.origin||u.hostname==='cdnjs.cloudflare.com'){ // 앱 파일: 인터넷 되면 새 것, 안 되면 보관본
    // 같은 사이트 파일은 휴대폰 브라우저 캐시(최대 10분)를 믿지 않고 늘 서버에 새 판인지 물어봄(바뀐 게 없으면 짧은 답만 옴)
    const req=u.origin===location.origin?new Request(e.request.url,{cache:'no-cache',credentials:'same-origin'}):e.request;
    e.respondWith(fetch(req).then(r=>{if(r.ok){const cp=r.clone();caches.open(APP).then(c=>c.put(e.request,cp))}return r})
      .catch(()=>caches.match(e.request,{ignoreSearch:true}).then(h=>h||(e.request.mode==='navigate'?caches.match('./index.html'):Response.error()))));}
});
