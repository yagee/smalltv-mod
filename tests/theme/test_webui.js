// Exercise the real theme UI functions with a small DOM adapter, no browser dependency.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const html=fs.readFileSync('src/webui.html','utf8');
const code=html.slice(html.indexOf('function themeRequest('),html.indexOf('function upload(){'));
const jsonHelper=html.slice(html.indexOf('function j('),html.indexOf('// tabs'));
const nodes={};
for(const id of ['themeSelect','themeUseBtn','themeDetails','themeStatus','mode'])nodes[id]={value:'',textContent:'',disabled:false,children:[],appendChild(child){this.children.push(child)}};
let response,requests=[],toast='';
const context={
 $:id=>nodes[id],C:{},Promise,JSON,Math,FormData:class {},
 document:{createElement:()=>({})},j:async()=>response,
 fetch:async(path,options)=>{requests.push([path,JSON.parse(options.body)]);return {ok:true,json:async()=>({id:'broken'})}},
 toast:message=>toast=message,sv:(id,value)=>nodes[id].value=value,modeChanged:()=>{}
};
vm.createContext(context);vm.runInContext(code,context);
(async()=>{
 const helperContext={fetch:async()=>({ok:false,status:500,json:async()=>({error:'could not save settings'})})};
 vm.createContext(helperContext);vm.runInContext(jsonHelper,helperContext);
 await assert.rejects(helperContext.j('/api/config'),/could not save settings/);
 response={selected:'broken',freeBytes:65536,themes:[
  {id:'healthy',name:'Clock',version:'1',bytes:100,valid:true},
  {id:'broken',name:'broken',bytes:1234,valid:false,error:'Invalid or truncated package'}]};
 await context.loadThemes();
 assert.equal(nodes.themeSelect.children.length,2);
 assert.match(nodes.themeSelect.children[1].textContent,/invalid package/);
 assert.equal(nodes.themeUseBtn.disabled,true);
 assert.match(nodes.themeDetails.textContent,/Invalid or truncated package/);
 context.selectTheme();assert.equal(requests.length,0);assert.match(toast,/valid installed theme/);
 context.deleteTheme();await new Promise(resolve=>setImmediate(resolve));
 assert.equal(requests[0][0],'/api/themes/delete');assert.equal(requests[0][1].id,'broken');
 nodes.themeSelect.value='healthy';context.themeChoiceChanged();assert.equal(nodes.themeUseBtn.disabled,false);
 response={selected:'',freeBytes:65536,themes:[]};await context.loadThemes();assert.equal(nodes.themeUseBtn.disabled,true);
 // A save the device refuses (or never answers) must say so: the Save
 // buttons used to show nothing when the request failed.
 const saveCode=html.slice(html.indexOf('function saveAll('),html.indexOf('// wifi networks'));
 let saveToast='';
 const saveContext={j:async()=>{throw new Error('not enough memory')},collect:()=>({}),collectWifi:()=>[],
  toast:message=>saveToast=message,loadStatus:()=>{},setTimeout,JSON,
  authProblem:()=>'',gv:()=>''};   // saveAll() checks the password fields first
 vm.createContext(saveContext);vm.runInContext(saveCode,saveContext);
 for(const save of ['saveAll','saveWifi']){
  saveToast='';saveContext[save]();await new Promise(resolve=>setImmediate(resolve));
  assert.equal(saveToast,'Save failed: not enough memory',save);
 }
 // Choose two installed faces, reorder them and remove one.
 const element=()=>({children:[],set textContent(v){this.children=[]},append(...a){this.children.push(...a)},
  appendChild(e){this.children.push(e)},setAttribute(){}});
 context.document.createElement=element;
 nodes.themeRotationPanel=element();nodes.themeOrder=element();nodes.themeOrderNote=element();
 context.gc=()=>true;
 context.themeEntries=[{id:'one',name:'One'},{id:'bad',valid:false},{id:'two',name:'Two'}];
 context.drawThemeOrder();
 const rows=()=>nodes.themeOrder.children;
 assert.equal(rows().length,2);
 for(const i of [0,1]){
  const box=rows()[i].children[0];box.checked=true;box.onchange();
 }
 assert.equal(context.themeOrder.join(','),'one,two');
 assert(rows()[0].children[2].disabled);
 rows()[1].children[2].onclick();
 assert.equal(context.themeOrder.join(','),'two,one');
 const box=rows()[0].children[0];box.checked=false;box.onchange();
 assert.equal(context.themeOrder.join(','),'one');
 console.log('theme web UI tests passed');
})().catch(error=>{console.error(error);process.exitCode=1});
