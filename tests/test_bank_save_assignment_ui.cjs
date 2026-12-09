const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const source=fs.readFileSync(path.join(__dirname,'..','static','app.js'),'utf8');

test('Bank shows explicit assignment action only for tasks without a save',()=>{
  assert.doesNotThrow(()=>new vm.Script(source));
  assert.match(source,/data\.items\.filter\(task=>task\.save_id==null\)/);
  assert.match(source,/id="bank-assign-save"/);
  assert.match(source,/function openBankSaveAssignment\(unassigned\)/);
});

test('Bank assignment requires matching game save and confirmation',()=>{
  assert.match(source,/save\.game===game/);
  assert.match(source,/window\.confirm/);
  assert.match(source,/api\/bank\/assign-save/);
  assert.match(source,/result\.assigned/);
});

test('New Bank tasks choose a catalog game and allow an unassigned save',()=>{
  assert.match(source,/state\.bankGamesCatalog=gameCatalog/);
  assert.match(source,/id="bt-game" class="control" required/);
  assert.match(source,/id="bt-save" class="control"/);
  assert.match(source,/Sin partida asignada/);
  assert.match(source,/renderSaveChoices\(task\?\.save_id\)/);
  assert.match(source,/game,save_id:selectedSave\?\.id\|\|null/);
  assert.doesNotMatch(source,/if\(!editing&&!selectedSave\)/);
});

test('Bank dialogs preserve drafts on backdrop click and Escape and allow explicit dismissal',()=>{
  const elements=new Map();
  const element=selector=>{
    if(!elements.has(selector)){
      const classes=new Set();
      elements.set(selector,{
        value:'',
        classList:{
          add:name=>classes.add(name),
          remove:name=>classes.delete(name),
          contains:name=>classes.has(name),
          toggle:(name,on)=>on?classes.add(name):classes.delete(name),
        },
        setAttribute(){},
        addEventListener(type,handler){this[type]=handler;},
      });
    }
    return elements.get(selector);
  };
  const keydown=[];
  const document={
    querySelector:element,
    querySelectorAll:()=>[],
    addEventListener(type,handler){if(type==='keydown')keydown.push(handler);},
  };
  const context=vm.createContext({document});
  vm.runInContext(source.slice(0,source.indexOf("\ngo('shiny');")),context);
  const layer=element('#modal-layer');
  const backdropClick=()=>layer.click({target:layer,currentTarget:layer});
  const escape=()=>keydown.forEach(handler=>handler({key:'Escape'}));

  for(const [open,field,cancel] of [
    ['openBankTask()','#bt-pokemon','#bt-cancel'],
    ["openBankTask({game:'Crystal'})",'#bt-comments','#bt-cancel'],
    ['openBankSaveAssignment([])','#assign-bank-game','#assign-bank-cancel'],
  ]){
    vm.runInContext(open,context);
    element(field).value='Draft';
    backdropClick();
    assert.equal(layer.classList.contains('hidden'),false);
    escape();
    assert.equal(layer.classList.contains('hidden'),false);
    assert.equal(element(field).value,'Draft');
    element(cancel).click();
    assert.equal(layer.classList.contains('hidden'),true);
    vm.runInContext(open,context);
    element('#modal-close').click();
    assert.equal(layer.classList.contains('hidden'),true);
  }

  vm.runInContext("modal('Other dialog','')",context);
  backdropClick();
  assert.equal(layer.classList.contains('hidden'),true);
  vm.runInContext("modal('Other dialog','')",context);
  escape();
  assert.equal(layer.classList.contains('hidden'),true);
});
