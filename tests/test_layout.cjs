/* node --test tests/test_layout.cjs */
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const src = name => readFileSync(join(__dirname,'../static',name),'utf8');

test('folding cards survives list redraws and stays independent across sections',()=>{
  const app=src('app.js');
  let stored;
  const context={localStorage:{getItem:()=>stored,setItem:(_,value)=>{stored=value;}},document:{createElement:()=>({
    setAttribute(name,value){this[name]=value;},
    addEventListener(name,handler){this[name]=handler;},
  })}};
  require('node:vm').runInNewContext(app.slice(app.indexOf('const foldedCards='),app.indexOf('async function loadBankTable()')),context);
  function render(section){
    const cards=[1,2].map(id=>({
      dataset:{fold:section+'-'+id},
      classList:{toggle(name,value){this[name]=value;}},
      firstElementChild:{
        append(button){this.button=button;},
        querySelector:()=>({textContent:String(id)}),
      },
    }));
    const root={querySelectorAll:()=>cards,prepend(button){this.all=button;}};
    context.setupCardFolding(root);
    return {cards,all:root.all};
  }
  const hunts=render('hunt');
  hunts.cards[0].firstElementChild.button.click();
  assert.deepEqual([...context.loadFoldedCards()],['hunt-1']);
  assert.equal(render('hunt').cards[0].classList['is-folded'],true);
  assert.equal(render('bank').cards[0].classList['is-folded'],false);
  hunts.all.click();
  assert.equal(hunts.all.textContent,'Expandir todas');
  assert.deepEqual([...context.loadFoldedCards()],['hunt-1','hunt-2']);
  hunts.all.click();
  assert.equal(context.loadFoldedCards().size,0);
  assert.ok(hunts.cards.every(card=>card.firstElementChild.button['aria-expanded']==='true'));
});

test('Both Pokédex views share a sticky header while the list uses normal document scroll', () => {
  const app = src('app.js');
  const css = src('styles.css');
  assert.match(app, /class="dex-sticky-header"/);
  assert.match(css, /\.dex-sticky-header\s*\{[^}]*position:sticky;[^}]*top:0;/);
  assert.match(css, /\.pokedex-shell\{[^}]*overflow:visible;/);
  assert.doesNotMatch(css, /\.dex-list-body\s*\{[^}]*overflow-y\s*:\s*(auto|scroll)/);
});

test('Search icon uses an SVG and is centered independently of text font metrics', () => {
  const app = src('app.js');
  const css = src('styles.css');
  assert.match(app, /<svg class="dex-search-icon"/);
  assert.match(css, /\.dex-search-icon\s*\{[^}]*top:50%;[^}]*translateY\(-50%\)/);
  assert.match(css, /\.dex-controls \.search-wrap::before\{content:none;/);
});

test('Changing pages scrolls the rows below the persistent controls', () => {
  const app = src('app.js');
  assert.match(app, /function scrollDexToList\(\)/);
  assert.match(app, /scrollDexToList\(\);/);
  assert.match(app, /window\.scrollTo\(\{top:Math\.max\(0,top\),behavior:'instant'\}\)/);
});

test('Selected Pokémon preview sticks below dynamic header without trapping the index scroll', () => {
  const app = src('app.js');
  const css = src('styles.css');
  assert.match(app, /id="dex-spotlight-content" class="dex-spotlight-inner"/);
  assert.match(app, /function setupDexSpotlight\(\)/);
  assert.match(app, /new ResizeObserver\(update\)/);
  assert.match(app, /--dex-header-height/);
  assert.match(css, /\.dex-spotlight-inner\{position:sticky;top:calc\(var\(--dex-header-height, 160px\) \+ 10px\)/);
  assert.match(css, /\.pokedex-shell\{border:0;background:transparent;overflow:visible;/);
  assert.doesNotMatch(css, /\.dex-spotlight-inner\s*\{[^}]*overflow-y:\s*(auto|scroll)/);
  assert.match(css, /@media\(max-width:850px\)\{\s*\.dex-spotlight\{display:none\}/);
});

test('Pokédex and common panels use flat separators rather than nested cards', () => {
  const css = src('styles.css');
  assert.match(css, /\.dex-top\{border:0;background:transparent\}/);
  assert.match(css, /\.dex-list-body\{background:transparent\}/);
  assert.match(css, /\.panel\{background:transparent;border:0;border-top:/);
  assert.match(css, /\.stat-card\{background:transparent;border:0;/);
});
