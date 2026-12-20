const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const source=require('node:fs').readFileSync('static/app.js','utf8');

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
