'use strict';
const $ = id => document.getElementById(id);
const floor = Math.floor;
if($('analytics')&&location.origin==='https://yagee.github.io'&&!document.body.hasAttribute('data-offline')){
 document.head.append(document.importNode($('analytics').content,true));
}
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
function firmwarePreview(c,anim,frame,color,title,label){
 const lines=Number(!!title)+Number(!!label);
 const height=240-[7,30,59][lines];
 const rgb=parseInt(color.slice(1),16);
 const scale=anim.scale||16;
 const shades=Array.from({length:scale+1},(_,level)=>{
  const channel=(v,m)=>floor(floor(v*level/scale)*255/m);
  return [channel(rgb>>19,31),channel(rgb>>10&63,63),channel(rgb>>3&31,31)];
 });
 c.fillStyle='#000';c.fillRect(0,0,240,240);
 const colors=anim.palette||shades;
 const {w,h,levels,bitmap}=anim;
 const start=frame%4*w+floor(frame/4)*4*w*h;
 for(let y=0;y<h;y++)for(let x=0;x<w;x++){
  const pixel=colors[levels[start+y*4*w+x]], i=4*(y*w+x);
  bitmap.data[i]=pixel[0];bitmap.data[i+1]=pixel[1];bitmap.data[i+2]=pixel[2];bitmap.data[i+3]=255;
 }
 c.putImageData(bitmap,floor((240-w)/2),floor((height-h)/2));
 c.fillStyle='rgb('+shades[scale].join(',')+')';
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
 if(anim.single)loadFrames(anim.single);
 if(anim.palette)anim.palette=anim.palette.map(v=>[
  floor((v>>11)*255/31),floor((v>>5&63)*255/63),floor((v&31)*255/31)
 ]);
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
function loadClock(theme,priority='auto'){
 if(theme.sheet||theme.ready)return;
 if(!Object.keys(theme.sprites).length){
  theme.ready=true;
  return;
 }
 const image=theme.sheet=new Image();
 image.fetchPriority=priority;
 image.decoding='async';
 image.src='sprites/'+theme.id+'.png';
 image.decode().then(()=>{
  theme.ready=true;
  theme.screen.removeAttribute('title');
 }).catch(()=>{
  theme.sheet=null;
  theme.screen.title='Preview unavailable. Select to retry.';
 });
}
// Follow the local wall clock, including ThemeEngine's mean lunar month.
function clockSource(name,date){
 switch(name){
  case 'time.hour':return date.getHours();
  case 'time.minute':return date.getMinutes();
  case 'time.second':return date.getSeconds();
  case 'time.secondOfDay':return 3600*date.getHours()+60*date.getMinutes()+date.getSeconds();
  case 'time.moon':{
   const day=Date.UTC(date.getFullYear(),date.getMonth(),date.getDate())/1000;
   const age=day+clockSource('time.secondOfDay',date)-947182440;
   return floor(((age%2551443+2551443)%2551443)/86400);
  }
 }
}
function clockStop(stops,source){
 let stop=stops[0];
 for(const entry of stops){
  if(entry.at>source)break;
  stop=entry;
 }
 return stop.frame??stop.value;
}
function clockValue(binding,date){
 const source=clockSource(binding.source,date);
 if(binding.stops)return clockStop(binding.stops,source);
 const [a,b]=binding.input,[lo,hi]=binding.output;
 // Multiply first so half-degree positions round as in resolveNumericBinding.
 const v=Math.max(Math.min(a,b),Math.min(Math.max(a,b),source));
 const result=lo+(v-a)*(hi-lo)/(b-a);
 return Math.sign(result)*Math.round(Math.abs(result));
}
function clockVisible(rule,date){
 let v=clockSource(rule.source,date);
 if(v===undefined)return !!rule.missing;
 if(rule.every)v%=rule.every;
 return rule.in.some(([a,b])=>(a===null||a<=v)&&(b===null||v<=b));
}
function clockFrame(layer,date,ms){
 const binding=layer.bind?.frame;
 let start=0,frames=layer.frames;
 if(binding){
  const group=clockValue(binding,date);
  if(!binding.group)return group;
  frames=binding.group;
  start=frames*group;
  if(layer.lastGroup!==group){
   layer.lastGroup=group;
   layer.since=ms;
  }
  ms-=layer.since;
 }
 const frame=floor(Math.max(0,ms)*layer.fps/1000);
 return start+(layer.loop?frame%frames:Math.min(frame,frames-1));
}
// Invert ThemeEngine::textRow's integer sampling so canvas never blends partial pixels.
const fontGrids=new Map();
function fontGrid(size){
 if(!fontGrids.has(size)){
  const cell=Math.ceil(size*6/8);
  const edges=(length,count)=>Array.from({length:count+1},(_,i)=>Math.ceil(i*length/count));
  fontGrids.set(size,{cell,cols:edges(cell,6),rows:edges(size,8)});
 }
 return fontGrids.get(size);
}
// Match ThemeEngine's fixed-point direction and round-capped linePixel test.
function handSin(degrees){
 const a=((degrees%360)+360)%360;
 const t=(a%180)*16,k=t*(2880-t);
 return (a<180?1:-1)*Math.round(4*k*16384/(10368000-k));
}
function drawHand(ctx,layer,x,y,angle){
 const sx=handSin(angle),sy=-handSin(angle+90);
 const offset=(v,n)=>Math.sign(v)*Math.round(Math.abs(v)*n/16384);
 const x0=x-offset(sx,layer.tail||0),y0=y-offset(sy,layer.tail||0);
 const x1=x+offset(sx,layer.length),y1=y+offset(sy,layer.length);
 const dx=x1-x0,dy=y1-y0,len=dx*dx+dy*dy;
 const sw=layer.strokeWidth||1,r=Math.ceil(sw/2),limit=sw*sw;
 const left=Math.max(0,Math.min(x0,x1)-r),right=Math.min(239,Math.max(x0,x1)+r);
 const top=Math.max(0,Math.min(y0,y1)-r),bottom=Math.min(239,Math.max(y0,y1)+r);
 ctx.fillStyle=rgb565(layer.stroke);
 for(let j=top;j<=bottom;j++)for(let i=left;i<=right;i++){
  const u=i-x0,v=j-y0,dot=u*dx+v*dy,cross=u*dy-v*dx;
  const hit=dot<=0?4*(u*u+v*v)<=limit:
   dot>=len?4*((i-x1)**2+(j-y1)**2)<=limit:4*cross*cross<=limit*len;
  if(hit)ctx.fillRect(i,j,1,1);
 }
}
function drawClock(theme,date,ms){
 const ctx=context(theme.screen);
 const fields={
  HH:pad(date.getHours()),MM:pad(date.getMinutes()),SS:pad(date.getSeconds()),
  WD:clockDates[$('locale').value][0][date.getDay()],
  DD:pad(date.getDate()),MO:pad(date.getMonth()+1),YYYY:date.getFullYear(),
  MON:clockDates[$('locale').value][1][date.getMonth()]
 };
 ctx.fillStyle=rgb565(theme.background);
 ctx.fillRect(0,0,240,240);
 for(const layer of theme.layers){
  if(layer.show&&!layer.show.every(rule=>clockVisible(rule,date)))continue;
  const value=key=>{
   const binding=layer.bind?.[key];
   if(!binding)return layer[key];
   return clockValue(binding,date);
  };
  let x=value('x');
  const y=value('y');
  if(layer.shape==='hand'){
   drawHand(ctx,layer,x,y,value('angle'));
  }else if(layer.type==='shape'){
   ctx.fillStyle=rgb565(layer.fill);
   ctx.fillRect(x,y,value('width'),layer.height);
  }else if(layer.type==='text'){
   const text=layer.value.replace(/{(\w+)}/g,(_,key)=>fields[key]);
   const {cell,cols,rows}=fontGrid(layer.size);
   // Match Pixel Classic's embedded advances for the colon and narrow ones.
   const trim=layer.value==='{HH}:{MM}' ? floor(layer.size/8) : 0;
   const width=cell*text.length-(trim ? 2*trim*text.match(/[1:]/g).length : 0);
   if(layer.anchor==='top-center')x-=floor(width/2);
   if(layer.anchor==='top-right')x-=width;
   ctx.fillStyle=rgb565(value('color'));
   for(const ch of text){
    const inset=ch==='1'||ch===':' ? trim : 0;
    for(let i=0;i<5;i++){
     const bits=layer.value.includes('{') ? pixelClassic[ch][i] : font5.charCodeAt((ch.charCodeAt(0)-32)*5+i);
     for(let j=0;j<8;j++)if(bits&(1<<j)){
      ctx.fillRect(x-inset+cols[i],y+rows[j],cols[i+1]-cols[i],rows[j+1]-rows[j]);
     }
    }
    x+=cell-2*inset;
   }
  }else{
   const index=layer.type==='animation'?clockFrame(layer,date,ms):layer.still??0;
   const tile=theme.sprites[layer.source];
   const sx=index%tile.columns*tile.w,sy=tile.y+floor(index/tile.columns)*tile.h;
   ctx.drawImage(theme.sheet,sx,sy,tile.w,tile.h,x,y,tile.w,tile.h);
  }
 }
}
let featured=catalog.find(t=>t.id==='orbital-dawn')||catalog[0], enlarged;
let demoStart=0;
function renderClocks(ms){
 const date=$('live').checked?new Date():new Date(new Date(2026,8,23,23,58,56).getTime()+ms-demoStart);
 if(preview){
  preview.sheet=preview.art.sheet;
  preview.ready=preview.art.ready;
  showPreview($('dayCycle').hidden?date:sceneTime(date),ms);
 }
 for(const theme of catalog){
  if(!theme.ready)continue;
  const targets=[];
  if(!theme.card.hidden&&theme.inView)targets.push(theme.screen);
  if(featured===theme&&heroVisible)targets.push($('featured'));
  if(!targets.length)continue;
  const key=$('locale').value+floor(date.getTime()/1000)+'/'+theme.motion.map(l=>clockFrame(l,date,ms)).join('/');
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
const number=n=>n.toLocaleString('en-US');
const redrawRate=s=>number(s.pixels)+' px/s';
const mode=()=>$('inspect').checked?$('simulation').value:'live';
function makeMap(stats){
 const map=document.createElement('canvas');
 map.width=map.height=240;
 const counts=new Uint16Array(240*240);
 for(const [x,y,w,h,n] of stats.regions){
  for(let j=Math.max(0,y);j<Math.min(240,y+h);j++){
   for(let i=Math.max(0,x);i<Math.min(240,x+w);i++)counts[j*240+i]+=n;
  }
 }
 const ctx=context(map),pixels=ctx.createImageData(240,240);
 for(let i=0;i<counts.length;i++){
  const hits=counts[i];
  pixels.data.set(hits>=240?[255,77,94,157]:hits>=60?[255,193,57,137]:[39,222,128,64],4*i);
 }
 ctx.putImageData(pixels,0,0);
 return map;
}

// One independent preview clock keeps the gallery running at the original rate.
let preview,scan;
// Scrubbing freezes the clock in this viewer only. Sprite loops keep playing.
let selectedMinute=null;
const phaseButtons=[...$('phases').querySelectorAll('button')];
function sceneTime(date){
 const minute=selectedMinute??(date.getHours()*60+date.getMinutes());
 const time=pad(floor(minute/60))+':'+pad(minute%60);
 if($('previewTime').value!==time){
  $('timeOfDay').value=minute;
  $('timeOfDay').setAttribute('aria-valuetext',time);
  $('previewTime').value=time;
 }
 if(selectedMinute===null)return date;
 const frozen=new Date(date);
 frozen.setHours(0,minute,0,0);
 return frozen;
}
function setMinute(minute){
 selectedMinute=minute;
 $('resetTime').disabled=minute===null;
 scan=null;
 preview.key=null;
 renderClocks(performance.now());
}
$('timeOfDay').oninput=e=>setMinute(e.target.valueAsNumber);
$('resetTime').onclick=()=>setMinute(null);
function showEdition(edition){
 const base=enlarged;
 const t=base.cycle?.[edition]||base;
 loadClock(base,'high');
 context($('large')).clearRect(0,0,240,240);
 $('scenePicker').hidden=!base.cycle;
 $('dayCycle').hidden=edition!=='live';
 for(const button of phaseButtons){
  button.setAttribute('aria-pressed',button.dataset.scene===edition);
 }
 $('sceneNote').textContent=edition==='live'?'Lighting follows the device clock. The slider only affects this preview.':
  'Fixed lighting. The clock and animations keep running.';
 selectRate(false,t,base);
 setMinute(null);
}
for(const button of phaseButtons)button.onclick=()=>showEdition(button.dataset.scene);
function selectRate(eco,t=preview.edition,art=preview.art){
 const layers=t.layers.map(l=>({...l}));
 const motion=layers.filter(l=>l.type==='animation');
 if(eco)for(const l of motion)l.fps=t.eco.fps;
 const surface=document.createElement('canvas');
 surface.width=surface.height=240;
 preview={...t,edition:t,art,sprites:art.sprites,layers,motion,screen:surface,key:null,profile:eco?t.eco.profile:t.profile};
 const s=preview.profile;
 $('variants').hidden=!t.eco;
 if(t.eco){
  $('normalRate').textContent='Standard · '+t.motion[0].fps+' FPS';
  $('ecoRate').textContent='Eco · '+t.eco.fps+' FPS';
  $('normalRate').setAttribute('aria-pressed',!eco);
  $('ecoRate').setAttribute('aria-pressed',eco);
 }
 const selected=eco?t.eco:t;
 const download=packageFor(selected);
 $('save').href=download.url;
 $('studioDownload').hidden=!selected.studio;
 if(selected.studio)$('studio').href=selected.studio;
 else $('studio').removeAttribute('href');
 $('modalLanguage').hidden=!t.ruSize;
 $('modalCompat').textContent=t.ruSize?$('compat').textContent:'This clock has no weekday or month names.';
 $('save').textContent=eco?'Download Eco .stheme':'Download .stheme';
 $('rateNote').textContent=eco?'Slower motion · Separate installation':'';
 $('info').textContent='Spec '+t.spec+' · v'+t.version+' · '+Math.ceil(download.size/1024)+' KiB';
 $('numbers').replaceChildren();
 for(const [name,value] of [
  ['Display writes',redrawRate(s)],['Pixels changing',s.changed+'%'],
  ['Row writes / s',number(s.rows)],['Package data',number(s.kib)+' KiB/s'],
  ['Read calls / s',number(s.reads)],['Peak update',number(s.peak)+' px'],
  ['Peak outside midnight',number(s.regular)+' px']
 ]){
  const key=document.createElement('dt'),val=document.createElement('dd');
  key.textContent=name;val.textContent=value;
  $('numbers').append(key,val);
 }
 const savings=t.before?.kib?Math.round(100*(1-s.kib/t.before.kib)):0;
 $('savings').textContent=savings>0?savings+'% less package data than the source theme':'';
 $('warnings').textContent=s.hints.join(' · ');
 changeMode();
}
function changeMode(){
 $('metrics').hidden=!$('inspect').checked;
 $('legend').hidden=mode()!=='map';
 $('speedBox').hidden=mode()!=='scan';
 scan=null;
 preview.key=null;
 if(mode()==='map'&&!preview.map)preview.map=makeMap(preview.profile);
}
function showPreview(date,ms){
 if(!preview.ready)return;
 const ctx=context($('large'));
 // During a transfer hold the frame still. On completion pick the newest due frame.
 if(scan){
  const lines=Math.min(scan.height,floor((ms-scan.start)*Number($('budget').value)/scan.width));
  if(lines>scan.done){
   const y=scan.y+scan.done,h=lines-scan.done;
   ctx.drawImage(preview.screen,0,y,240,h,0,y,240,h);
   scan.done=lines;
  }
  if(lines<scan.height)return;
  scan=null;
 }
 const frames=preview.motion.map(l=>clockFrame(l,date,ms));
 const second=floor(date.getTime()/1000);
 const key=second+'/'+frames.join('/');
 if(preview.key===key)return;
 const previous=preview.key;
 const moved=preview.motion.filter((l,i)=>frames[i]!==preview.frames?.[i]);
 drawClock(preview,date,ms);
 preview.key=key;
 preview.frames=frames;
 if(mode()==='scan'&&previous){
  // Use the area of moving windows as the transfer cost. For time-bound
  // graphics and changes of minute, approximate the load with replay peaks.
  const minute=floor(second/60);
  const nextMinute=minute!==preview.minute;
  const bound=preview.layers.some(l=>l.bind?.x||l.bind?.width);
  const y=nextMinute||bound?0:Math.min(...moved.map(l=>l.y));
  const bottom=nextMinute||bound?240:Math.max(...moved.map(l=>l.y+l.height));
  const pixels=nextMinute?preview.profile.peak:bound?preview.profile.regular:
   moved.reduce((sum,l)=>sum+l.width*l.height,0);
  if(pixels&&bottom>y)scan={start:ms,done:0,y,height:bottom-y,width:pixels/(bottom-y)};
 }
 preview.minute=floor(second/60);
 if(!scan){
  ctx.drawImage(preview.screen,0,0);
  if(mode()==='map')ctx.drawImage(preview.map,0,0);
 }
}
function enlarge(theme,edition=theme.edition){
 enlarged=theme;
 $('modalTitle').textContent=theme.name;
 $('inspect').checked=$('performanceMode').checked;
 $('simulation').value='live';
 showEdition(edition);
 $('viewer').showModal();
}
$('normalRate').onclick=()=>selectRate(false);
$('ecoRate').onclick=()=>selectRate(true);
$('simulation').onchange=changeMode;
$('inspect').onchange=changeMode;
$('budget').oninput=()=>{
 $('budgetLabel').textContent=number(Number($('budget').value)*1000)+' px/s';
 if(preview)changeMode();
};
$('budget').oninput();
$('performanceMode').onchange=()=>{
 const enabled=$('performanceMode').checked;
 $('profileIntro').hidden=!enabled;
 for(const t of catalog)t.badge.hidden=!enabled;
};
$('close').onclick=()=>$('viewer').close();
$('viewer').onclose=()=>{enlarged=preview=scan=null};
$('viewer').onclick=e=>{
 // A checkbox can resize the dialog before its click bubbles up.
 // Only backdrop clicks target the dialog itself outside its bounds.
 if(e.target!==e.currentTarget)return;
 const box=e.currentTarget.getBoundingClientRect();
 if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)$('viewer').close();
};
function cycle(step){
 featured=catalog[(catalog.indexOf(featured)+step+catalog.length)%catalog.length];
 $('featuredName').textContent=featured.name;
 if(step){
  loadClock(featured,'high');
  const target=$('featured');
  target.source=null;
  context(target).clearRect(0,0,240,240);
 }
 renderClocks(performance.now());
}
$('device').onclick=()=>enlarge(featured);
$('next').onclick=()=>cycle(1);
$('prev').onclick=()=>cycle(-1);
$('live').onchange=()=>{demoStart=performance.now();renderClocks(demoStart)};
let heroVisible=true;
const visibleClocks=new IntersectionObserver(entries=>{
 for(const {target,isIntersecting} of entries){
  if(target===$('device')){
   heroVisible=isIntersecting;
   if(isIntersecting)loadClock(featured,'high');
  }else{
   target.clock.inView=isIntersecting;
   if(isIntersecting)loadClock(target.clock);
  }
 }
},{rootMargin:'150px 0px'});
visibleClocks.observe($('device'));
for(const theme of catalog){
 const card=theme.card=document.createElement('article');
 card.innerHTML='<button class="screen">'+canvas+icon('expand')+'</button><div class="caption"><div><strong></strong><small></small></div><a download>'+icon('download')+'</a></div>';
 card.querySelector('strong').textContent=theme.name;
 const link=card.querySelector('a');
 link.setAttribute('aria-label','Download '+theme.name);
 const button=card.querySelector('button');
 button.setAttribute('aria-label','Enlarge '+theme.name);
 button.onclick=()=>enlarge(theme);
 theme.screen=card.querySelector('canvas');
 const badge=theme.badge=document.createElement('div');
 badge.className='perfBadge';
 badge.hidden=true;
 // Fixed scenes reference the same tiles as the Live clock.
 for(const t of Object.values(theme.cycle||{})){
  Object.assign(t,{spec:theme.spec,background:theme.background,url:'themes/'+t.id+'.stheme'});
 }
 theme.edition=theme.cycle?'live':null;
 theme.url='themes/'+theme.id+'.stheme';
 theme.motion=theme.layers.filter(l=>l.type==='animation');
 card.append(badge);
 $('clocks').append(card);
 card.clock=theme;
 visibleClocks.observe(card);
}
const modalLocale=$('locale').cloneNode(true);
modalLocale.id='modalLocale';
$('modalLanguage').append(modalLocale);
function packageFor(item){
 if($('locale').value==='ru'&&item.ruSize){
  return {url:'ru/'+item.url.split('/').pop(),size:item.ruSize};
 }
 return {url:item.url,size:item.size??item.profile.size};
}
function updateCard(t){
 const item=packageFor(t);
 const extra=t.edition==='live'?' · Live':t.eco?' · Eco':'';
 t.card.querySelector('a').href=item.url;
 t.card.querySelector('small').textContent='Spec '+t.spec+' · '+Math.ceil(item.size/1024)+' KiB'+extra;
 const status=document.createElement('b');
 status.textContent=t.profile.hints.length?'Review':'Measured';
 if(t.profile.hints.length)status.className='review';
 t.badge.replaceChildren(status,redrawRate(t.profile),document.createElement('br'),
  t.profile.kib+' KiB/s'+(t.eco?' · Eco available':''));
}
function setLocale(lang){
 $('locale').value=modalLocale.value=lang;
 $('bundle').href=lang==='ru'?'downloads/themes-ru.zip':'downloads/themes.zip';
 $('compat').textContent=lang==='ru'?
  'Russian downloads include Cyrillic fonts. Requires smalltv-mod 3.21.0 or later. Set Clock language to Russian on your device.':
  'Preview language only. Dates follow the clock language on your device. Choose Russian for packages with Cyrillic fonts.';
 for(const t of catalog)updateCard(t);
 if(preview)selectRate(!!preview.edition.eco&&$('ecoRate').getAttribute('aria-pressed')==='true');
 renderClocks(performance.now());
}
modalLocale.onchange=$('locale').onchange=e=>setLocale(e.target.value);
setLocale($('locale').value);
$('install').onclick=()=>{
 $('guide').open=true;
 $('guide').parentElement.scrollIntoView();
};
let activeFilter='all';
function filterClocks(mode){
 activeFilter=mode;
 $('liveIntro').hidden=mode!=='live';
 const query=$('search').value.trim().toLowerCase();
 for(const button of $('filters').children)button.setAttribute('aria-pressed',button.dataset.filter===mode);
 for(const t of catalog){
  t.card.hidden=!t.name.toLowerCase().includes(query)||!(mode==='all'||mode==='live'&&t.cycle||mode==='animated'&&t.animated||
    mode==='analog'&&t.layers.some(l=>l.shape==='hand')||mode==='eco'&&t.eco||
    mode==='minute'&&t.layers.some(l=>l.bind?.width||l.bind?.x?.source==='time.second'));
 }
 const count=catalog.filter(t=>!t.card.hidden).length;
 $('count').textContent=count;
 $('empty').hidden=count!==0;
}
for(const button of $('filters').children)button.onclick=()=>filterClocks(button.dataset.filter);
$('search').oninput=()=>filterClocks(activeFilter);
$('clearSearch').onclick=()=>{$('search').value='';filterClocks('all')};
const params=new URLSearchParams(location.search);
filterClocks(params.get('filter')==='live'?'live':'all');
cycle(0);

const quote=value=>"'"+value.replaceAll("'","'\\''")+"'";
const presets={done:'TASK DONE',info:'INFO',warning:'WARNING',alert:'ALERT',waiting:'NEEDS YOU'};
// Untinted RGB565 accents from NotifyTypes.h, expanded to RGB888.
const presetColors={info:'#0081ff',warning:'#ffff00',alert:'#ff0000',done:'#de7552',waiting:'#de7552'};
let payload,paused=false,elapsed=0,previous=performance.now();
function updateRequest(){
 if(!effectsReady)return;
 const host=$('host').value.trim(),ttl=$('ttl').valueAsNumber;
 const name=$('anim').value;
 const builtin=!!notifications[name].builtin;
 $('customSupport').hidden=builtin;
 $('builtinSupport').hidden=!builtin;
 $('animationFiles').hidden=builtin;
 if(!builtin){
  const link=$('animationDownload');
  link.download=name+'.sanim';
  link.href='animations/'+link.download;
  link.querySelector('span').textContent='Download '+link.download;
  $('animationSize').textContent=Math.ceil(notifications[name].bytes/1024)+' KiB';
 }
 const custom=$('customColor').checked;
 const title=$('titleText').value,label=$('labelText').value;
 payload={type:$('preset').value,anim:name};
 if(custom)payload.color=$('ink').value;
 if(title.trim())payload.title=title;
 if(label.trim())payload.label=label;
 if(Number.isFinite(ttl))payload.ttl=ttl;
 const color=payload.color||presetColors[payload.type];
 $('ink').hidden=!custom;
 $('presetSwatch').hidden=custom;
 $('presetSwatch').style.backgroundColor=color;
 $('hex').textContent=color.toUpperCase();
 $('selection').textContent=name+' · 240 × 240'+(notifications[name].palette?' · Text color only':'');
 for(const [key,item] of Object.entries(notifications)){
  item.button.setAttribute('aria-pressed',name===key);
  item.last=-1;
 }
 let error='';
 if(!/^[a-z0-9][a-z0-9.-]*(:[0-9]{1,5})?$/i.test(host))error='Enter a hostname or IP address.';
 else if(!$('ttl').validity.valid)error='Use 2–120 whole seconds.';
 else if(/[^ -~]/.test(title+label))error='Use printable ASCII text.';
 $('status').textContent=error;
 const json=JSON.stringify(payload,null,2);
 $('json').textContent=error?'':json;
 const auth=$('auth').checked?' --digest --user admin':'';
 $('curl').textContent=error?'':"curl"+auth+" -H 'Content-Type: application/json' --data "+quote(JSON.stringify(payload))+" "+quote('http://'+host+'/api/notify');
 for(const b of $('request').querySelectorAll('[data-copy]'))b.disabled=!!error;
}
let effectsReady=false,loadingEffects=false;
function loadEffects(){
 if(effectsReady)return updateRequest();
 if(loadingEffects)return;
 loadingEffects=true;
 $('status').textContent='Loading animations…';
 const script=document.createElement('script');
 script.src='notifications.js';
 script.onerror=()=>{
  loadingEffects=false;
  $('status').textContent='Could not load animations. Reopen this section to retry.';
 };
 script.onload=()=>{
  for(const [name,item] of Object.entries(notifications)){
   $(item.builtin?'builtinOptions':'editionOptions').append(new Option(name,name,name==='codex'));
   const button=item.button=document.createElement('button');
   button.className='effect';
   button.innerHTML=canvas+'<strong>'+name+'</strong>';
   button.onclick=()=>{
    $('anim').value=name;
    updateRequest();
    $('builder').scrollIntoView();
   };
   item.screen=button.querySelector('canvas');
   $(item.builtin?'builtinEffects':'effects').append(button);
  }
  effectsReady=true;
  $('status').textContent='';
  updateRequest();
  Object.values(notifications).forEach(loadFrames);
 };
 document.head.append(script);
}
function effectFrame(item,ms){
 if(!item.holds)return floor(ms/item.period)%item.frames;
 let time=ms%item.holds.reduce((sum,hold)=>sum+hold,0);
 return item.holds.findIndex(hold=>(time-=hold)<0);
}
function renderEffects(){
 for(const [name,item] of Object.entries(notifications)){
  const anim=item.single&&!(payload.title&&payload.label)?item.single:item;
  if(!anim.levels||$('gallery').hidden&&name!==payload.anim)continue;
  const frame=effectFrame(anim,elapsed);
  if(frame===item.last)continue;
  item.last=frame;
  const title=payload.title||(!payload.label?presets[payload.type]:'');
  firmwarePreview(context(item.screen),anim,frame,payload.color||presetColors[payload.type],title,payload.label);
  if(name===payload.anim)context($('selected')).drawImage(item.screen,0,0);
 }
}
$('settings').onsubmit=e=>e.preventDefault();
$('customColor').oninput=()=>{
 if($('customColor').checked)$('ink').value=$('ink').defaultValue;
};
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
function route(){
 const page=location.hash.slice(1);
 const api=page==='api';
 const editor=api||page==='animations'||page==='notifications';
 $('viewer').close();
 $('home').hidden=editor||page==='firmware';
 $('firmware').hidden=page!=='firmware';
 $('builder').hidden=!editor;
 if(!$('home').hidden&&page!=='themes')loadClock(featured,'high');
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
  $('builderNote').textContent=api?'Build a request for your SmallTV. This page never contacts your device.':'Preview any animation in your browser and customize the two lines of text.';
  loadEffects();
 }
 if(page==='themes')$('themes').scrollIntoView();
 else window.scrollTo(0,0);
}
window.addEventListener('hashchange',route);
route();
const requestedClock=params.get('clock');
const initialClock=catalog.find(t=>t.id===requestedClock);
if(initialClock&&!$('home').hidden){
 const edition=params.get('edition');
 enlarge(initialClock,Object.hasOwn(initialClock.cycle||{},edition)?edition:initialClock.edition);
}
function tick(ms){
 if(!$('home').hidden)renderClocks(ms);
 if(effectsReady&&!$('builder').hidden){
  if(!paused)elapsed+=ms-previous;
  renderEffects();
 }
 previous=ms;
 requestAnimationFrame(tick);
}
requestAnimationFrame(tick);
