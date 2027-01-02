const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const source=require('node:fs').readFileSync('static/app.js','utf8');

test('hunt deletion requires confirmation and clears only the deleted selection',async()=>{
  let accepted=false,refreshes=0;
  const requests=[];
  const context=vm.createContext({
    confirm:message=>{assert.match(message,/Lugia/);return accepted;},
    request:(url,options)=>requests.push([url,options.method]),
    nf:new Intl.NumberFormat(),state:{page:'hunts'},keyboardHuntId:7,
    huntSelections:new Map([[7,1],[8,1]]),foldedCards:new Set(['hunt-7']),
    renderHunts:()=>refreshes++,toast:()=>{},saveFoldedCards(){},
  });
  vm.runInContext(source.slice(source.indexOf('async function deleteHunt('),source.indexOf('async function renderHunts(')),context);
  const remove=()=>context.deleteHunt({id:7,pokemon:'Lugia',attempts:15,recorded_phases:1},{dataset:{fold:'hunt-7'}},{});
  await remove();
  assert.equal(requests.length,0);
  assert.equal(context.keyboardHuntId,7);
  accepted=true;
  await remove();
  assert.deepEqual(requests,[['/api/hunts/7','DELETE']]);
  assert.equal(refreshes,1);
  assert.equal(context.keyboardHuntId,null);
  assert.deepEqual([...context.huntSelections.keys()],[8]);
  assert.equal(context.foldedCards.size,0);
});

test('configured shortcut adds once and ignores repeats, modifiers, forms and modals',()=>{
  let keydown,clicks=0,editing=false,modal=false;
  const card={querySelector:()=>({click(){clicks++;}})};
  const document={
    activeElement:{matches:()=>editing},
    querySelector:()=>({closest:()=>card}),
    addEventListener(type,fn){keydown=fn;},
  };
  const context=vm.createContext({document,state:{page:'hunts'},huntKey:'KeyK',
    $:()=>({classList:{contains:()=>!modal}})});
  vm.runInContext(source.slice(source.indexOf('// Counter keyboard shortcut'),source.indexOf("\ngo('shiny');")),context);
  const press=options=>keydown({code:'KeyK',preventDefault(){},...options});
  press();
  press({repeat:true});
  press({ctrlKey:true});
  press({code:'Space'});
  editing=true;
  press();
  editing=false;
  modal=true;
  press();
  assert.equal(clicks,1);
});

test('tap counts once, holding repeats and release or cancellation stops it',async()=>{
  const events={};
  const button={
    isConnected:true,
    setPointerCapture(){},
    addEventListener(name,handler){events[name]=handler;},
  };
  let timer=null, count=0;
  const context=vm.createContext({
    window:{addEventListener(){},removeEventListener(){}},
    setTimeout(callback){timer=callback;return 1;},
    clearTimeout(){timer=null;},
  });
  vm.runInContext(source.slice(source.indexOf('function bindCounter('),source.indexOf('async function renderHunts(')),context);
  context.bindCounter(button,async()=>{count++;return true;});
  const press=()=>events.pointerdown({button:0,isPrimary:true,pointerId:1});
  press();
  events.pointerup();
  events.click({detail:1});
  assert.equal(count,1);
  press();
  await timer();
  await timer();
  events.pointerup();
  events.click({detail:1});
  assert.equal(count,3);
  assert.equal(timer,null);
  press();
  events.pointercancel();
  assert.equal(timer,null);
  events.click({detail:0});
  assert.equal(count,4);
});
