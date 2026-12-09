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
