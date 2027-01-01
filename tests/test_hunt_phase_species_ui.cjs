'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname,'..','static','app.js'),'utf8');

test('Phase form stores species separately from notes, remaining optional',()=>{
  assert.doesNotThrow(()=>new vm.Script(source));
  assert.match(source,/id="phase-species"/);
  assert.match(source,/id="phase-note"/);
  assert.match(source,/species:\$\('#phase-species'\)\.value\.trim\(\)\|\|null/);
});

test('Phase history escapes species and leaves old notes unchanged',()=>{
  assert.match(source,/phase\.species\?/);
  assert.match(source,/html\(phase\.species\)/);
  assert.match(source,/html\(phase\.note\)/);
});
