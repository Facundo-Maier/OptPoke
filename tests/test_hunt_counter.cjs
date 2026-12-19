const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const source=require('node:fs').readFileSync('static/app.js','utf8');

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
