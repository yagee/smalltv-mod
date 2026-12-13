'use strict';
const $ = id => document.getElementById(id);
const floor = Math.floor;
/* The 5x8 bitmap font in stheme.py is the classic font of the Adafruit GFX
Library (glcdfont.c, https://github.com/adafruit/Adafruit-GFX-Library), the
same font the firmware draws through GFX Library for Arduino. It was copied
from SmallTV Studio's src/core/font.ts. Its licence follows.

Software License Agreement (BSD License)

Copyright (c) 2012 Adafruit Industries.  All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

- Redistributions of source code must retain the above copyright notice,
  this list of conditions and the following disclaimer.
- Redistributions in binary form must reproduce the above copyright notice,
  this list of conditions and the following disclaimer in the documentation
  and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE
LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
POSSIBILITY OF SUCH DAMAGE.
 */
const font5=atob('AAAAAAAAAF8AAAAHAAcAFH8UfxQkKn8qEiMTCGRiNklWIFAACAcDAAAcIkEAAEEiHAAqHH8cKggIPggIAIBwMAAICAgICAAAYGAAIBAIBAI+UUlFPgBCf0AAcklJSUYhQUlNMxgUEn8QJ0VFRTk8SklJMUEhEQkHNklJSTZGSUkpHgAAFAAAAEA0AAAACBQiQRQUFBQUAEEiFAgCAVkJBj5BXVlOfBIREnx/SUlJNj5BQUEif0FBQT5/SUlJQX8JCQkBPkFBUXN/CAgIfwBBf0EAIEBBPwF/CBQiQX9AQEBAfwIcAn9/BAgQfz5BQUE+fwkJCQY+QVEhXn8JGSlGJklJSTIDAX8BAz9AQEA/HyBAIB8/QDhAP2MUCBRjAwR4BANhWUlNQwB/QUFBAgQIECAAQUFBfwQCAQIEQEBAQEAAAwcIACBUVHhAfyhERDg4REREKDhERCh/OFRUVBgACH4JAhikpJx4fwgEBHgARH1AACBAQD0AfxAoRAAAQX9AAHwEeAR4fAgEBHg4REREOPwYJCQYGCQkGPx8CAQECEhUVFQkBAQ/RCQ8QEAgfBwgQCAcPEAwQDxEKBAoREyQkJB8RGRUTEQACDZBAAAAdwAAAEE2CAACAQIEAg==');
function firmwarePreview(c,name,frame,color,title,label){
 const lines=Number(!!title)+Number(!!label);
 const height=240-[7,30,59][lines];
 const rgb=parseInt(color.slice(1),16);
 const anim=notifications[name];
 const shades=Array.from({length:17},(_,level)=>{
  const channel=(v,m)=>floor(floor(v*level/16)*255/m);
  return [channel(rgb>>19,31),channel(rgb>>10&63,63),channel(rgb>>3&31,31)];
 });
 c.fillStyle='#000';c.fillRect(0,0,240,240);
 const {w,h,levels,bitmap}=anim;
 const start=frame%4*w+floor(frame/4)*4*w*h;
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  const pixel=shades[levels[start+y*4*w+x]], i=4*(y*w+x);
  bitmap.data[i]=pixel[0];bitmap.data[i+1]=pixel[1];bitmap.data[i+2]=pixel[2];bitmap.data[i+3]=255;
 }
 c.putImageData(bitmap,floor((240-w)/2),floor((height-h)/2));
 c.fillStyle='rgb('+shades[16].join(',')+')';
 function line(str,y){
  if(/[^ -~]/.test(str)){
   c.font='bold 18px monospace';c.textAlign='center';c.textBaseline='top';c.fillText(str,120,y,228);return;
  }
  let x=120-str.length*6;
  for(const ch of str){
   for(let col=0;col<5;col++){
    const bits=font5.charCodeAt((ch.charCodeAt(0)-32)*5+col);
    for(let k=0;k<8;k++)if(bits&(1<<k))c.fillRect(x+2*col,y+2*k,2,2);
   }
   x+=12;
  }
 }
 if(title)line(title,label?197:217);
 if(label)line(label,217);
}
async function loadFrames(anim){
 const img=new Image();
 img.src='data:image/png;base64,'+anim.png;
 await img.decode();
 const canvas=document.createElement('canvas');
 canvas.width=img.width;canvas.height=img.height;
 const ctx=canvas.getContext('2d');
 ctx.drawImage(img,0,0);
 const pixels=ctx.getImageData(0,0,img.width,img.height).data;
 anim.levels=Uint8Array.from({length:img.width*img.height},(_,i)=>pixels[4*i]);
 anim.bitmap=ctx.createImageData(anim.w,anim.h);
}

const icon = id => '<svg aria-hidden="true"><use href="#'+id+'"/></svg>';
const canvas = '<canvas width="240" height="240"></canvas>';
const context = element => element.getContext('2d');
const pad = n => String(n).padStart(2,'0');
const redBlue = n => floor((n>>3)*255/31);
const green = n => floor((n>>2)*255/63);
function rgb565(hex){
 const n=parseInt(hex.slice(1),16);
 return 'rgb('+[redBlue(n>>16),green(n>>8&255),redBlue(n&255)].join(',')+')';
}
async function sprite(data){
 const image=new Image();
 image.src='data:image/png;base64,'+data;
 await image.decode();
 const tile=document.createElement('canvas');
 tile.width=image.width;
 tile.height=image.height;
 const ctx=context(tile);
 ctx.drawImage(image,0,0);
 const frame=ctx.getImageData(0,0,tile.width,tile.height);
 const p=frame.data;
 for(let i=0;i<p.length;i+=4){
  p[i]=redBlue(p[i]);
  p[i+1]=green(p[i+1]);
  p[i+2]=redBlue(p[i+2]);
 }
 ctx.putImageData(frame,0,0);
 return tile;
}
function drawClock(theme,date,ms){
 const ctx=context(theme.screen);
 const fields={
  HH:pad(date.getHours()),MM:pad(date.getMinutes()),SS:pad(date.getSeconds()),
  WD:'Sun Mon Tue Wed Thu Fri Sat'.split(' ')[date.getDay()],
  DD:pad(date.getDate()),MO:pad(date.getMonth()+1),YYYY:date.getFullYear(),
  MON:'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[date.getMonth()]
 };
 ctx.fillStyle=rgb565(theme.background);
 ctx.fillRect(0,0,240,240);
 for(const layer of theme.layers){
  const value=key=>{
   const binding=layer.bind?.[key];
   if(!binding)return layer[key];
   const [a,b]=binding.input,[lo,hi]=binding.output;
   return Math.round(lo+(date.getSeconds()-a)*(hi-lo)/(b-a));
  };
  let x=value('x');
  const y=layer.y;
  if(layer.type==='shape'){
   ctx.fillStyle=rgb565(layer.fill);
   ctx.fillRect(x,y,value('width'),layer.height);
  }else if(layer.type==='text'){
   const text=layer.value.replace(/{(\w+)}/g,(_,key)=>fields[key]);
   const scale=layer.size/8;
   if(layer.anchor==='top-center')x-=3*scale*text.length;
   if(layer.anchor==='top-right')x-=6*scale*text.length;
   ctx.fillStyle=rgb565(layer.color);
   for(const ch of text){
    for(let i=0;i<5;i++){
     const bits=font5.charCodeAt((ch.charCodeAt(0)-32)*5+i);
     for(let j=0;j<8;j++)if(bits&(1<<j))ctx.fillRect(x+i*scale,y+j*scale,scale,scale);
    }
    x+=scale*6;
   }
  }else{
   const index=layer.type==='animation'?floor(ms*layer.fps/1000)%layer.frames:0;
   ctx.drawImage(theme.sprites[layer.source][index],x,y);
  }
 }
}
let featured=catalog.find(t=>t.id==='orbital-dawn')||catalog[0], enlarged;
let demoStart=0;
function renderClocks(ms){
 const date=$('live').checked?new Date():new Date(new Date(2026,8,23,23,58,30).getTime()+ms-demoStart);
 for(const theme of catalog){
  if(!theme.ready)continue;
  const targets=[];
  if(!theme.card.hidden)targets.push(theme.screen);
  if(featured===theme)targets.push($('featured'));
  if(enlarged===theme)targets.push($('large'));
  if(!targets.length)continue;
  const key=floor(date.getTime()/1000)+'/'+theme.motion.map(l=>floor(ms*l.fps/1000)).join('/');
  if(theme.key!==key){
   drawClock(theme,date,ms);
   theme.key=key;
  }
  for(const target of targets){
   if(target===theme.screen||target.source===theme&&target.key===key)continue;
   context(target).drawImage(theme.screen,0,0);
   target.source=theme;
   target.key=key;
  }
 }
}
function enlarge(theme){
 enlarged=theme;
 $('modalTitle').textContent=theme.name;
 $('info').textContent=theme.info;
 $('save').href=theme.url;
 renderClocks(performance.now());
 $('viewer').showModal();
}
$('close').onclick=()=>$('viewer').close();
$('viewer').onclose=()=>{enlarged=null};
$('viewer').onclick=e=>{
 const box=$('viewer').getBoundingClientRect();
 if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)$('viewer').close();
};
function cycle(step){
 featured=catalog[(catalog.indexOf(featured)+step+catalog.length)%catalog.length];
 $('featuredName').textContent=featured.name;
 renderClocks(performance.now());
}
$('device').onclick=()=>enlarge(featured);
$('next').onclick=()=>cycle(1);
$('prev').onclick=()=>cycle(-1);
$('live').onchange=()=>{demoStart=performance.now();renderClocks(demoStart)};
for(const theme of catalog){
 const card=theme.card=document.createElement('article');
 theme.info='Spec '+theme.spec+' · v'+theme.version+' · '+Math.ceil(theme.size/1024)+' KiB';
 theme.url='themes/'+theme.id+'.stheme';
 theme.motion=theme.layers.filter(l=>l.type==='animation');
 card.innerHTML='<button class="screen">'+canvas+icon('expand')+'</button><div class="caption"><div><strong></strong><small></small></div><a download>'+icon('download')+'</a></div>';
 card.querySelector('strong').textContent=theme.name;
 card.querySelector('small').textContent=theme.info;
 const link=card.querySelector('a');
 link.href=theme.url;
 link.setAttribute('aria-label','Download '+theme.name);
 const button=card.querySelector('button');
 button.setAttribute('aria-label','Enlarge '+theme.name);
 button.onclick=()=>enlarge(theme);
 theme.screen=card.querySelector('canvas');
 $('clocks').append(card);
 Promise.all(Object.entries(theme.sprites).map(async ([name,frames])=>{
  theme.sprites[name]=await Promise.all(frames.map(sprite));
 })).then(()=>{theme.ready=true});
}
function filterClocks(mode){
 for(const button of $('filters').children)button.setAttribute('aria-pressed',button.dataset.filter===mode);
 for(const t of catalog){
  t.card.hidden=!(mode==='all'||mode==='animated'&&t.animated||mode==='studio'&&t.spec===1||
    mode==='minute'&&t.layers.some(l=>l.bind));
 }
 $('count').textContent=catalog.filter(t=>!t.card.hidden).length;
}
for(const button of $('filters').children)button.onclick=()=>filterClocks(button.dataset.filter);
filterClocks('all');
cycle(0);

const quote=value=>"'"+value.replaceAll("'","'\\''")+"'";
const presets={done:'TASK DONE',info:'INFO',warning:'WARNING',alert:'ALERT',waiting:'NEEDS YOU'};
let payload,paused=false,elapsed=0,previous=performance.now();
function updateRequest(){
 const host=$('host').value.trim(),ttl=$('ttl').valueAsNumber;
 const name=$('anim').value;
 payload={type:$('preset').value,anim:name,color:$('ink').value,title:$('titleText').value,label:$('labelText').value,ttl};
 $('hex').textContent=payload.color.toUpperCase();
 $('selection').textContent=name+' · 240 × 240';
 for(const [key,item] of Object.entries(notifications)){
  item.button.setAttribute('aria-pressed',name===key);
  item.last=-1;
 }
 let error='';
 if(!/^[a-z0-9][a-z0-9.-]*(:[0-9]{1,5})?$/i.test(host))error='Enter a hostname or IP address.';
 else if(!$('ttl').validity.valid)error='Use 2–120 whole seconds.';
 else if(/[^ -~]/.test(payload.title+payload.label))error='Use printable ASCII text.';
 $('status').textContent=error;
 const json=JSON.stringify(payload,null,2);
 $('json').textContent=error?'':json;
 const auth=$('auth').checked?' --digest --user admin':'';
 $('curl').textContent=error?'':"curl"+auth+" -H 'Content-Type: application/json' --data "+quote(JSON.stringify(payload))+" "+quote('http://'+host+'/api/notify');
 for(const b of $('request').querySelectorAll('[data-copy]'))b.disabled=!!error;
}
for(const [name,item] of Object.entries(notifications)){
 $('anim').add(new Option(name,name));
 const button=item.button=document.createElement('button');
 button.className='effect';
 button.innerHTML=canvas+'<strong>'+name+'</strong>';
 button.onclick=()=>{
  $('anim').value=name;
  updateRequest();
  $('builder').scrollIntoView();
 };
 item.screen=button.querySelector('canvas');
 $('effects').append(button);
}
function renderEffects(){
 for(const [name,item] of Object.entries(notifications)){
  if(!item.levels||$('gallery').hidden&&name!==payload.anim)continue;
  const frame=floor(elapsed/item.period)%item.frames;
  if(frame===item.last)continue;
  item.last=frame;
  const title=payload.title||(!payload.label?presets[payload.type]:'');
  firmwarePreview(context(item.screen),name,frame,payload.color,title,payload.label);
  if(name===payload.anim)context($('selected')).drawImage(item.screen,0,0);
 }
}
$('settings').onsubmit=e=>e.preventDefault();
$('settings').oninput=updateRequest;
$('settings').onreset=()=>setTimeout(updateRequest,0);
$('pause').onclick=()=>{
 paused=!paused;
 $('pause').textContent=paused?'Resume previews':'Pause previews';
};
for(const button of document.querySelectorAll('[data-copy]')){
 button.onclick=async()=>{
  const target=$(button.dataset.copy);
  let copied=true;
  try{await navigator.clipboard.writeText(target.textContent)}
  catch{
   const range=document.createRange();
   range.selectNodeContents(target);
   const selection=getSelection();
   selection.removeAllRanges();
   selection.addRange(range);
   copied=document.execCommand('copy');
   if(copied)selection.removeAllRanges();
  }
  button.textContent=copied?'Copied':'Select and copy';
  setTimeout(()=>{button.textContent='Copy '+({json:'JSON',curl:'cURL',hash:'hash'}[target.id])},1500);
 };
}
if(document.body.hasAttribute('data-offline')||location.protocol==='file:'){
 const path=document.body.hasAttribute('data-offline')?'firmware.bin':'../dist/firmware.bin';
 for(const link of document.querySelectorAll('.binary'))link.href=path;
}
let loaded=false;
function route(){
 const page=location.hash.slice(1);
 const api=page==='api';
 const editor=api||page==='animations'||page==='notifications';
 $('viewer').close();
 $('home').hidden=editor||page==='firmware';
 $('firmware').hidden=page!=='firmware';
 $('builder').hidden=!editor;
 for(const link of document.querySelectorAll('nav a')){
  const current=api?'api':editor?'animations':page==='firmware'?'firmware':'themes';
  if(link.hash==='#'+current)link.setAttribute('aria-current','page');
  else link.removeAttribute('aria-current');
 }
 if(editor){
  $('gallery').hidden=api;
  $('reference').hidden=!api;
  $('builderTag').textContent=api?'Developer tools':'Notifications';
  $('builderHeading').textContent=api?'API builder':'Animation studio';
  $('builderNote').textContent=api?'Build a request for your SmallTV. This page never contacts your device.':'Choose an effect and customize the two lines below it. Previews loop until you pause them.';
  if(!loaded){
   loaded=true;
   Object.values(notifications).forEach(loadFrames);
  }
  updateRequest();
 }
 if(page==='themes')$('themes').scrollIntoView();
 else window.scrollTo(0,0);
}
window.addEventListener('hashchange',route);
route();
function tick(ms){
 if(!$('home').hidden)renderClocks(ms);
 if(!$('builder').hidden){
  if(!paused)elapsed+=ms-previous;
  renderEffects();
 }
 previous=ms;
 requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
