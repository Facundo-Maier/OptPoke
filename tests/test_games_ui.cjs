'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname,'..');
const js=fs.readFileSync(path.join(root,'static/app.js'),'utf8');
const html=fs.readFileSync(path.join(root,'static/index.html'),'utf8');
const css=fs.readFileSync(path.join(root,'static/styles.css'),'utf8');

test('game icons use the local cache, including Suicune for Crystal',()=>{
  const context={};
  vm.runInNewContext(js.slice(js.indexOf('const gameIcons='),js.indexOf('async function renderGames')),context);
  assert.match(context.gameIcon('Crystal'),/245\.png/);
  assert.equal(context.gameIcon('Pokémon Cristal'),context.gameIcon('Crystal'));
  assert.equal(context.gameIcon('Esmeralda'),context.gameIcon('Emerald'));
  assert.match(js,/class="bank-game-title">\$\{gameIcon\(game\)\}/);
  assert.equal(context.gameIcon('Unknown'),'');
  for(const [game,id] of Object.entries({
    'Omega Ruby':10078,'Alpha Sapphire':10077,'Ultra Sun':10155,'Ultra Moon':10156,
    'Brilliant Diamond':10245,'Shining Pearl':10246,Ruby:383,Sapphire:382,Diamond:483,Pearl:484,
  }))assert.ok(context.gameIcon(game).includes(id+'.png'),game);
  for(const game of vm.runInNewContext('[...gameIcons.keys()]',context)){
    for(const [,file] of context.gameIcon(game).matchAll(/src="([^"]+)"/g)){
      const url=new URL(file,'http://localhost');
      assert.equal(url.pathname,'/api/sprites/image');
      assert.match(url.searchParams.get('url'),/\/sprites\/pokemon\/\d+\.png$/);
    }
  }
});

test('hunt form filters profiles and restores custom odds when changing games',async()=>{
  const elements=new Map();
  function $(id){
    if(!elements.has(id))elements.set(id,{
      value:'',classList:{toggle(){}},
      addEventListener(type,handler){this[type]=handler;},
      set innerHTML(markup){
        this.options=markup;
        this.value=markup.match(/value="([^"]*)"/)?.[1]||'';
      }
    });
    return elements.get(id);
  }
  const custom={key:'custom',name:'Personalizado'};
  const catalog=[
    {game:'Sword',methods:[custom,{key:'da',name:'DA',denominator:300,charm_denominator:100}]},
    {game:'Crystal',methods:[custom,{key:'dv_breeding',name:'Cría con DVs',crosses:[
      {key:'ditto',name:'Ditto',denominator:64},{key:'equal',name:'50/50',denominator:128}]}]},
    {game:'Pearl',methods:[custom,{key:'poke_radar',name:'Poké Radar',denominator:3139,charm_denominator:3139}]},
  ];
  const items=[{id:1,game:'Sword',name:'Alpha',shiny_charm:1},
    {id:2,game:'Crystal',name:'Beta',shiny_charm:0}];
  const context=vm.createContext({$,state:{page:'hunts'},html:String,modal(){},closeModal(){},
    request:async url=>url==='/api/hunts/methods'?catalog:{items}});
  vm.runInContext(js.slice(js.indexOf('async function createHuntModal'),js.indexOf('function editHuntModal')),context);
  await context.createHuntModal();
  const game=$('#h-game'),method=$('#h-method'),profile=$('#h-profile'),odds=$('#h-denom');
  game.value='Sword';game.change();
  odds.value='8192';odds.input();
  method.value='da';method.change();
  assert.equal(odds.value,300);
  assert.doesNotMatch(profile.options,/Beta/);
  profile.value='1';profile.change();
  assert.equal(odds.value,100);
  game.value='Crystal';game.change();
  assert.doesNotMatch(method.options,/DA/);
  assert.equal(odds.value,'8192');
  assert.equal(odds.readOnly,false);
  method.value='dv_breeding';method.change();
  assert.equal(odds.value,64);
  $('#h-cross').value='equal';$('#h-cross').change();
  assert.equal(odds.value,128);
  game.value='Pearl';game.change();
  method.value='poke_radar';method.change();
  assert.match($('#h-rule').textContent,/40/);
  assert.equal(odds.readOnly,true);
});

test('sidebar can open and collapse with an accessible persistent toggle',()=>{
  assert.doesNotThrow(()=>new vm.Script(js));
  assert.match(html,/id="sidebar-toggle"[^>]+aria-expanded="false"/);
  assert.match(html,/class="sidebar-toggle sidebar-edge-toggle"/);
  assert.match(css,/\.sidebar-edge-toggle\{[\s\S]*position:fixed/);
  const header=html.split('<header class="topbar">',2)[1].split('</header>',1)[0];
  assert.doesNotMatch(header,/sidebar-toggle/);
  assert.match(html,/id="app-shell"/);
  assert.match(html,/data-page="games"/);
  assert.match(js,/function setSidebar\(open\)/);
  assert.match(js,/sidebar\.inert=!open/);
  assert.match(css,/sidebar-collapsed \.sidebar/);
});
test('games manage separate save profiles and Bank selects them',()=>{
  assert.match(js,/async function renderGames\(\)/);
  assert.match(js,/function openGameSave\(game,save=null\)/);
  assert.match(js,/\/api\/game-saves/);
  assert.match(js,/id="bt-save"/);
  assert.match(js,/game,save_id:selectedSave\?\.id\|\|null/);
  assert.match(js,/id="bt-game"/);
  assert.match(js,/Sin partida asignada/);
});

test('both Dex views expose a clearly disabled games filter placeholder',()=>{
  assert.match(js,/id="dex-available-games-only" type="checkbox" disabled/);
  assert.match(js,/Solo mostrar Pokémon obtenibles en mis juegos/);
  assert.match(js,/Próximamente · filtro sin implementar/);
  assert.doesNotMatch(js,/new URLSearchParams\([^)]*available_games_only/);
});

test('Bank updates save options on initial render and when changing games',async()=>{
  const elements=new Map();
  const $=id=>{
    if(!elements.has(id))elements.set(id,{addEventListener(type,handler){this[type]=handler;}});
    return elements.get(id);
  };
  const state={bankGame:'Cristal',bankSaveFilter:'2'};
  const responses={
    '/api/bank?pending=false':{items:[],games:[{game:'Cristal'},{game:'Esmeralda'}]},
    '/api/overview':{bank:{}},
    '/api/game-saves':{items:[
      {id:1,game:'Cristal',name:'Partida A'},
      {id:2,game:'Esmeralda',name:'Partida B'},
    ]},
    '/api/games':[],
  };
  const filters=[];
  const context=vm.createContext({
    $,state,app:{},html:String,head:()=>'',stat:()=>'',
    request:async url=>responses[url],
    loadBankTable:()=>filters.push([state.bankGame,state.bankSaveFilter]),
  });
  vm.runInContext(js.slice(js.indexOf('async function renderBank()'),js.indexOf('function openBankSaveAssignment(')),context);
  await context.renderBank();

  const saves=$('#bank-save-filter');
  assert.match(saves.innerHTML,/Todas las partidas/);
  assert.match(saves.innerHTML,/Sin partida asignada/);
  assert.match(saves.innerHTML,/Partida A/);
  assert.doesNotMatch(saves.innerHTML,/Partida B/);
  assert.deepEqual(filters.at(-1),['Cristal','']);

  saves.change({target:{value:'1'}});
  assert.deepEqual(filters.at(-1),['Cristal','1']);
  $('#bank-game').change({target:{value:'Esmeralda'}});
  assert.doesNotMatch(saves.innerHTML,/Partida A/);
  assert.match(saves.innerHTML,/Partida B/);
  assert.equal(saves.value,'');
  assert.deepEqual(filters.at(-1),['Esmeralda','']);

  $('#bank-game').change({target:{value:''}});
  assert.match(saves.innerHTML,/Partida A/);
  assert.match(saves.innerHTML,/Partida B/);
});
