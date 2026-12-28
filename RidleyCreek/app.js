/* Ridley Creek flood model: depth map, click to read, flow chart. Results come from data/storms.json, one entry per storm. */
{
const $=i=>document.getElementById(i),C=[[188,223,245],[107,181,232],[47,127,196],[20,70,127],[43,15,84]],cut=[.25,.5,1,2,4];
$('cols').innerHTML=C.map(c=>`<i style="background:rgb(${c})"></i>`).join('');
const n=v=>v.toLocaleString('en-US');let M,S,now,map,layer,last,pin,cache={};
const load=async u=>{const r=await fetch(u);if(!r.ok)throw Error(u);return r};
const at=(x,y)=>L.latLng(-y,x);
async function depths(s){
  if(cache[s.id])return cache[s.id];
  const b=await createImageBitmap(await(await load('data/'+s.depth_file)).blob(),{colorSpaceConversion:'none',premultiplyAlpha:'none'});
  const c=document.createElement('canvas');c.width=M.w;c.height=M.h;const g=c.getContext('2d',{willReadFrequently:true});g.drawImage(b,0,0);
  const im=g.getImageData(0,0,M.w,M.h),p=im.data,v=new Int16Array(M.w*M.h);
  for(let i=0,k=0;i<v.length;i++,k+=4){
    const d=p[k]+256*p[k+1];v[i]=p[k+2]>127?d:-1;const f=d*.05;let j=-1;while(j<4&&f>=cut[j+1])j++;
    if(j<0)p[k+3]=0;else{p[k]=C[j][0];p[k+1]=C[j][1];p[k+2]=C[j][2];p[k+3]=235}}
  g.putImageData(im,0,0);const url=URL.createObjectURL(await new Promise(r=>c.toBlob(r)));
  return cache[s.id]={v,url}}
function read(){
  if(!last)return;const x=Math.floor(last.lng),y=Math.floor(-last.lat),d=x<0||y<0||x>=M.w||y>=M.h?-1:cache[now.id].v[y*M.w+x],b=document.createElement('b');
  b.textContent=d<0?'Outside the model':d*.05<.1?'Dry':(d*.05).toFixed(1)+' ft deep';
  $('read').replaceChildren(b,d<0?'No results here.':'Highest water here in the '+now.name+'.');
  pin?pin.setLatLng(last):pin=L.circleMarker(last,{radius:6,color:'#13263a',weight:2,fillColor:'#fff',fillOpacity:1}).addTo(map)}
async function show(s){
  const d=await depths(s);now=s;
  layer?layer.setUrl(d.url):layer=L.imageOverlay(d.url,[[-M.h,0],[0,M.w]],{className:'depth'}).addTo(map);
  for(const b of $('storms').children)b.setAttribute('aria-pressed',b.dataset.id===s.id);
  $('find').textContent=`The ${s.name} drops ${s.rain} inches of rain in 24 hours and puts more than half a foot of water on about ${n(s.acres)} acres, creek channels included.`;
  $('fp').textContent=`The creek peaks at ${n(s.peak)} cubic feet per second, ${s.peak_h} hours after the rain starts. Bars show inches of rain each hour.`;
  read();chart()}
function chart(){
  if(!now)return;const w=$('flow').clientWidth,h=230,l=46,b=h-24,X=t=>l+t/27*(w-l-8),top=Math.ceil(Math.max(...S.flatMap(s=>s.cfs))/1000)*1000,st=top>5000?2000:1000,Y=q=>b-q/top*(b-14),mr=Math.max(...S.flatMap(s=>s.bars));let o='';
  now.bars.forEach((v,i)=>o+=`<rect x="${X(i)+1}" y="14" width="${Math.max(X(1)-X(0)-2,1)}" height="${v/mr*70}" fill="var(--fa-line)"/>`);
  for(let q=0;q<=top;q+=st)o+=`<line x1="${l}" x2="${w-8}" y1="${Y(q)}" y2="${Y(q)}" stroke="var(--fa-line)" stroke-width=".7"/><text x="${l-6}" y="${Y(q)+4}" text-anchor="end">${n(q)}</text>`;
  for(let t=0;t<=24;t+=6)o+=`<text x="${X(t)}" y="${h-5}" text-anchor="middle">${t?t+' h':'0'}</text>`;
  o+=`<polyline fill="none" stroke="var(--fa-river)" stroke-width="3" stroke-linejoin="round" points="${now.hours.map((t,i)=>X(t)+','+Y(now.cfs[i])).join(' ')}"/>`;$('flow').innerHTML=o}
async function start(){
  [[M],S]=await Promise.all(['map.json','storms.json'].map(async u=>(await load('data/'+u)).json()));
  const all=[[-M.h,0],[0,M.w]],calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
  map=L.map('map',{crs:L.CRS.Simple,minZoom:-3.5,maxZoom:3,zoomSnap:.25,preferCanvas:true,attributionControl:false,maxBounds:L.latLngBounds(all).pad(.2),zoomAnimation:!calm,fadeAnimation:!calm});
  map.fitBounds(all);L.imageOverlay('data/ground.jpg',all).addTo(map);
  const ll=a=>a.map(p=>at(p[0],p[1]));
  const bl=L.polygon(M.buildings.map(b=>[ll(b)]),{color:'#555',weight:1,fillColor:'#fff',fillOpacity:.35,interactive:false}),rd=L.polyline(M.roads.map(ll),{color:'#8a5a2b',weight:1.2,interactive:false}).addTo(map);
  L.polygon(ll(M.edge),{color:'#13263a',weight:2,dashArray:'6 5',fill:false,interactive:false}).addTo(map);
  const tags=L.layerGroup().addTo(map);
  const names=()=>{const z=map.getZoom(),k=2**z,v=map.getBounds(),put=[];tags.clearLayers();
    z>=-.25?bl.addTo(map):bl.remove();rd.setStyle({weight:z>=0?2:1});if(z<-1.25)return;
    for(const [t,x,y,len] of [...M.labels].sort((a,b)=>b[3]-a[3])){const p=at(x,y),q=map.latLngToContainerPoint(p),w=t.length*4+8;
      if(!v.contains(p)||len*k<t.length*5||put.some(r=>Math.abs(r[0]-q.x)<r[2]+w&&Math.abs(r[1]-q.y)<20))continue;
      put.push([q.x,q.y,w]);const e=document.createElement('div');e.textContent=t;L.marker(p,{interactive:false,keyboard:false,icon:L.divIcon({className:'',iconSize:[0,0],html:Object.assign(e,{className:'tag'})})}).addTo(tags)}};
  map.on('moveend',names);map.on('click',e=>{last=e.latlng;read()});
  for(const s of S){const b=document.createElement('button');b.textContent=s.name;b.dataset.id=s.id;b.onclick=()=>show(s);$('storms').append(b)}
  await show(S[0]);
  $('toall').onclick=()=>map.fitBounds(all);names();
  const ro=new ResizeObserver(()=>{map.invalidateSize();chart()});ro.observe($('map'));ro.observe($('flow'))}
start().catch(e=>{console.error(e);$('find').textContent='The results did not load. Reload the page to try again.'})
}
