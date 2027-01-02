'use strict';
const $ = (selector, root=document) => root.querySelector(selector);
const app = $('#app');
const state = {page:'shiny',search:'',status:'all',sort:'dex',offset:0,limit:72,bankGame:'',bankSaveFilter:'',bankAll:false,gameSearch:'',gamesOnlyActive:false,bankSaves:[],bankGamesCatalog:[],selectedGoalId:null,dexRequestSeq:0};
const html = (x) => String(x??'').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const nf = new Intl.NumberFormat('es-UY');
const percent = n => (Number(n)*100).toLocaleString('es-UY',{maximumFractionDigits:2}) + '%';
let dexSpotlightObserver=null;
const pages = {shiny:'Shiny Dex',normal:'Living Dex',bank:'Plan Bank',games:'Juegos y partidas',hunts:'Cacerías',compare:'Comparador',settings:'Configuración'};

const shell=$('#app-shell'),sidebar=$('#sidebar'),menuToggle=$('#sidebar-toggle');
function setSidebar(open){
  shell.classList.toggle('sidebar-collapsed',!open);
  sidebar.inert=!open;
  menuToggle.setAttribute('aria-expanded',String(open));
  menuToggle.setAttribute('aria-label',open?'Cerrar menú':'Abrir menú');
  try{localStorage.setItem('optpoke-menu-open',open?'1':'0');}catch(_){}
}
menuToggle.addEventListener('click',()=>setSidebar(shell.classList.contains('sidebar-collapsed')));
$('#sidebar-backdrop').addEventListener('click',()=>setSidebar(false));
document.addEventListener('keydown',event=>{if(event.key==='Escape'&&!shell.classList.contains('sidebar-collapsed'))setSidebar(false);});
let remembered=false;
try{remembered=localStorage.getItem('optpoke-menu-open')==='1';}catch(_){}
setSidebar(remembered&&!window.matchMedia('(max-width:900px)').matches);
function toast(message){const el=$('#toast');el.textContent=message;el.classList.remove('hidden');setTimeout(()=>el.classList.add('hidden'),3500);}
async function request(url,options={}){
  const response=await fetch(url,{...options,headers:{'Content-Type':'application/json',...(options.headers||{})}});
  if(!response.ok){let detail='Error '+response.status;try{const data=await response.json();detail=typeof data.detail==='string'?data.detail:detail;}catch{}throw Error(detail);}
  return response.json();
}
async function patch(url,data){return request(url,{method:'PATCH',body:JSON.stringify(data)});}
let dismissModalOnBackdropOrEscape=true;
function modal(title,content,{dismissOnBackdropOrEscape=true}={}){
  dismissModalOnBackdropOrEscape=dismissOnBackdropOrEscape;
  $('#modal-title').textContent=title;
  $('#modal-content').innerHTML=content;
  $('#modal-layer').classList.remove('hidden');
}
function closeModal(){$('#modal-layer').classList.add('hidden');}
$('#modal-close').addEventListener('click',closeModal);
$('#modal-layer').addEventListener('click',e=>{
  if(dismissModalOnBackdropOrEscape&&e.target===e.currentTarget)closeModal();
});
document.addEventListener('keydown',e=>{
  if(dismissModalOnBackdropOrEscape&&e.key==='Escape')closeModal();
});
async function go(page){
  if(dexSpotlightObserver){dexSpotlightObserver.disconnect();dexSpotlightObserver=null;}
  state.page=page;state.search='';state.status='all';state.sort='dex';state.offset=0;state.selectedGoalId=null;state.dexRequestSeq++;
  document.querySelectorAll('.nav-item').forEach(el=>el.classList.toggle('selected',el.dataset.page===page));
  $('#breadcrumb-current').textContent=pages[page];
  app.innerHTML='<div class="loading">Cargando…</div>';
  window.scrollTo({top:0,behavior:'instant'});
  try {if(page==='shiny'||page==='normal')await renderDex();else if(page==='bank')await renderBank();else if(page==='games')await renderGames();else if(page==='hunts')await renderHunts();else if(page==='settings')await renderSettings();else await renderCompare();}
  catch(e){app.innerHTML=`<div class="empty"><strong>No se pudo cargar</strong>${html(e.message)}</div>`;}
}
document.querySelectorAll('.nav-item').forEach(b=>b.addEventListener('click',()=>{go(b.dataset.page);if(window.matchMedia('(max-width:900px)').matches)setSidebar(false);}));
const head=(eyebrow,title,description,actions='')=>`<div class="eyebrow">${eyebrow}</div><div class="heading-row"><div><h1>${title}</h1><p class="description">${description}</p></div><div class="headline-actions">${actions}</div></div>`;
const stat=(label,done,total,foot)=>`<div class="stat-card"><div class="stat-label">${label}</div><div class="stat-number">${nf.format(done||0)}<span> / ${nf.format(total||0)}</span></div><div class="progress-track"><div class="progress-fill" style="width:${total?Math.min(100,Math.max(0,100*done/total)):0}%"></div></div><div class="stat-footer">${foot}</div></div>`;
function possibleSprite(item){
  // Source selection and fallbacks are managed by sprites.js.
  // The original form and shininess are preserved even when no image is found.
  return `<img loading="lazy" decoding="async" data-sprite-key="${html(item.form_key)}" alt="${html(item.species)}${item.form_name ? ' · '+html(item.form_name) : ''}${state.page==='shiny' ? ' shiny' : ''}">
    <span class="sprite-placeholder fallback" title="Imagen de esta forma no disponible">${html(item.species.slice(0,2).toUpperCase())}</span>`;
}

function dexHeader(summary, isShiny){
  const current=isShiny?summary.shiny:summary.normal;
  const rate=current.total ? (current.done/current.total)*100 : 0;
  return `<section class="dex-top" aria-label="Resumen de Pokédex">
    <div class="dex-titlebar"><span class="dex-title-mark" aria-hidden="true">◈</span><span>Pokédex Nacional</span><span class="dex-title-type">${isShiny?'✦ SHINY':'LIVING DEX'}</span></div>
    <div class="dex-summary"><span class="dex-summary-primary"><strong id="dex-summary-done">${nf.format(current.done)}</strong> / <strong>${nf.format(current.total)}</strong> en HOME</span>
    <div class="dex-summary-track" role="progressbar" aria-label="Progreso de la colección" aria-valuenow="${current.done}" aria-valuemax="${current.total}"><div id="dex-summary-fill" class="dex-summary-fill" style="width:${rate}%"></div></div>
    <span class="dex-summary-secondary">🔒 ${isShiny?`<strong id="dex-summary-locked">${nf.format(current.locked)}</strong>`:'—'} candados · <strong id="dex-summary-ot">${nf.format(current.ot_exceptions || 0)}</strong> OT ajeno</span>
    </div>
  </section>`;
}
async function updateDexSummary(){
  const overview=await request('/api/overview');
  const current=state.page==='shiny'?overview.shiny:overview.normal;
  const done=$('#dex-summary-done'), fill=$('#dex-summary-fill'), locked=$('#dex-summary-locked'), ot=$('#dex-summary-ot');
  if(done) done.textContent=nf.format(current.done);
  if(fill) fill.style.width=`${current.total?100*current.done/current.total:0}%`;
  const track=$('.dex-summary-track');if(track)track.setAttribute('aria-valuenow',current.done);
  if(locked)locked.textContent=nf.format(current.locked);
  if(ot)ot.textContent=nf.format(current.ot_exceptions || 0);
}
function renderDexSpotlight(goal){
  const pane=$('#dex-spotlight-content');if(!pane)return;
  if(!goal){pane.innerHTML='<div class="dex-spotlight-empty">No hay Pokémon para mostrar.</div>';return;}
  const label=window.OptPokeDex.labelFor(goal);
  const dex=goal.dex_number==null?'????':String(goal.dex_number).padStart(4,'0');
  pane.innerHTML=`<div class="dex-preview-caption">POKÉMON SELECCIONADO <span>#${dex}</span></div>
    <div class="dex-preview-stage"><div class="dex-preview-image">${possibleSprite(goal)}</div></div>
    <div class="dex-preview-name">${html(goal.species)}</div>
    <div class="dex-preview-form">${html(goal.form_name||'Forma base')}</div>
    <div class="dex-preview-details"><span>Estado</span><strong>${label==='Con candado'?'🔒 ':''}${label}</strong>${goal.pending_evolution && goal.in_home<goal.target?'<span>Evolución</span><strong>Por evolucionar</strong>':''}<span>OT</span><strong>${goal.ot_exception?'OT ajeno':'Sin marca'}</strong><span>En HOME</span><strong>${goal.in_home} / ${goal.target}</strong></div>
    <button class="dex-preview-edit" type="button" id="dex-preview-edit">Editar objetivo <span aria-hidden="true">↗</span></button>`;
  $('#dex-preview-edit').addEventListener('click',()=>openGoal(goal));
  const previewImage=pane.querySelector('img[data-sprite-key]');
  if(previewImage)window.OptPokeSprites.loadSprite(previewImage,goal,state.page==='shiny');
}
async function renderDex(){
  const result=await request('/api/overview');
  const isShiny=state.page==='shiny';
  app.innerHTML=`<div class="dex-sticky-header">`+dexHeader(result,isShiny)+
    `<div class="dex-controls"><div class="search-wrap"><svg class="dex-search-icon" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/></svg><input class="control" id="dex-search" aria-label="Buscar Pokémon" placeholder="Pokémon, forma o número..." value="${html(state.search)}"></div>
       <select id="dex-filter" aria-label="Filtrar por estado" class="control select"><option value="all">Todos</option><option value="missing">Pendientes</option><option value="done">En HOME</option><option value="locked">Con candado</option><option value="ot_exception">OT ajeno</option><option value="pending_evolution">Por evolucionar</option></select>
       <select id="dex-sort" aria-label="Ordenar Pokémon" class="control select"><option value="dex">Nº Pokédex</option><option value="name">Nombre A–Z</option></select><nav id="dex-pagination" class="pagination" aria-label="Páginas de la Pokédex"></nav></div>
       <div class="dex-games-filter-planned" title="Próximamente: requiere catalogar qué especies y formas son obtenibles en cada juego.">
         <label><input id="dex-available-games-only" type="checkbox" disabled aria-describedby="dex-games-filter-note"> Solo mostrar Pokémon obtenibles en mis juegos</label>
         <span id="dex-games-filter-note">Próximamente · filtro sin implementar</span>
       </div></div>
     <div class="pokedex-shell"><aside id="dex-spotlight" class="dex-spotlight" aria-label="Vista del Pokémon seleccionado"><div id="dex-spotlight-content" class="dex-spotlight-inner"><div class="dex-spotlight-empty">Elegí un Pokémon del listado</div></div></aside>
     <section class="dex-index" aria-label="Índice de la Pokédex"><div class="dex-index-title"><span>Índice ${isShiny?'shiny':'normal'}</span><span class="dex-index-hint">Seleccioná una especie o cambiá su estado directamente</span></div>
     <div id="dex-container"></div></section></div>
     <div class="footer-attribution">Los sprites se descargan solamente la primera vez y se almacenan en tu PC. Para objetivos de varios ejemplares, el estado abre el editor de cantidades.</div>`;
  setupDexSpotlight();
  $('#dex-filter').value=state.status;$('#dex-sort').value=state.sort;
  let timer;
  $('#dex-search').addEventListener('input',e=>{clearTimeout(timer);timer=setTimeout(()=>{state.search=e.target.value;state.offset=0;loadDexList();},250)});
  $('#dex-filter').addEventListener('change',e=>{state.status=e.target.value;state.offset=0;loadDexList()});
  $('#dex-sort').addEventListener('change',e=>{state.sort=e.target.value;state.offset=0;loadDexList()});
  await loadDexList();
}
// Mantiene el panel del Pokémon seleccionado debajo de la cabecera persistente.
// ResizeObserver cubre los cambios de ancho, zoom y el salto de línea en filtros,
// sin adivinar una altura fija que podría solaparse con el sprite.
function setupDexSpotlight(){
  const header=$('.dex-sticky-header'), shell=$('.pokedex-shell');
  if(!header||!shell)return;
  const update=()=>shell.style.setProperty('--dex-header-height',Math.ceil(header.getBoundingClientRect().height)+'px');
  update();
  if(typeof ResizeObserver!=='undefined'){
    dexSpotlightObserver=new ResizeObserver(update);
    dexSpotlightObserver.observe(header);
  }
}
// Coloca la primera fila justo debajo de la cabecera fija al cambiar de página.
function scrollDexToList(){
  const list=$('.pokedex-shell'), header=$('.dex-sticky-header');
  if(!list||!header)return;
  const top=list.getBoundingClientRect().top+window.scrollY-header.getBoundingClientRect().height-8;
  window.scrollTo({top:Math.max(0,top),behavior:'instant'});
}
async function loadDexList(){
  const page=state.page;
  const seq=++state.dexRequestSeq;
  document.querySelectorAll('#dex-pagination button, #dex-pagination select').forEach(el=>el.disabled=true);
  const args=new URLSearchParams({kind:page,search:state.search,status:state.status,sort:state.sort,offset:state.offset,limit:state.limit});
  const data=await request('/api/goals?'+args);
  if(page!==state.page || seq!==state.dexRequestSeq)return;
  const container=$('#dex-container');if(!container)return;
  if(state.offset>0 && state.offset>=data.total){state.offset=Math.max(0,(Math.ceil(data.total/state.limit)-1)*state.limit);return loadDexList();}
  const pageNumber=Math.floor(state.offset/state.limit)+1;
  const pageCount=Math.max(1,Math.ceil(data.total/state.limit));
  // The range refers to entries in the *currently filtered and sorted list*,
  // not National Dex numbers (forms share Dex numbers).
  const pageOptions=Array.from({length:pageCount},(_,i)=>{
    const first=data.total?i*state.limit+1:0, last=Math.min((i+1)*state.limit,data.total);
    return `<option value="${i+1}" ${i+1===pageNumber?'selected':''}>${i+1} · ${nf.format(first)}–${nf.format(last)}</option>`;
  }).join('');
  $('#dex-pagination').innerHTML=`<button id="prev-page" class="btn btn-small" ${state.offset===0?'disabled':''}>← Anterior</button><label class="dex-page-picker">${nf.format(data.total)} · Página <select id="dex-jump-page" aria-label="Ir a la página y rango de resultados" class="dex-page-select">${pageOptions}</select> / ${pageCount}</label><button id="next-page" class="btn btn-small" ${state.offset+state.limit>=data.total?'disabled':''}>Siguiente →</button>`;
  $('#prev-page').addEventListener('click',()=>{state.offset=Math.max(0,state.offset-state.limit);loadDexList();scrollDexToList();});
  $('#next-page').addEventListener('click',()=>{state.offset+=state.limit;loadDexList();scrollDexToList();});
  $('#dex-jump-page').addEventListener('change',e=>{state.offset=(Number(e.target.value)-1)*state.limit;loadDexList();scrollDexToList();});
  if(!data.items.length){container.innerHTML=`<div class="dex-no-results">No se encontraron Pokémon para ese filtro.</div>`;renderDexSpotlight(null);return;}
  const selected=data.items.find(x=>x.id===state.selectedGoalId)||data.items[0];
  state.selectedGoalId=selected.id;
  container.innerHTML=window.OptPokeDex.renderRows(data.items,possibleSprite,state.selectedGoalId);
  const byId=new Map(data.items.map(item=>[item.id,item]));
  const byFormKey=new Map(data.items.map(item=>[item.form_key,item]));
  container.querySelectorAll('img[data-sprite-key]').forEach(image=>{
    const item=byFormKey.get(image.dataset.spriteKey);
    if(item)window.OptPokeSprites.loadSprite(image,item,page==='shiny');
  });
  function selectGoal(goal){
    state.selectedGoalId=goal.id;
    container.querySelectorAll('[data-row-goal]').forEach(row=>row.classList.toggle('is-selected',Number(row.dataset.rowGoal)===goal.id));
    container.querySelectorAll('[data-select-goal]').forEach(btn=>btn.setAttribute('aria-pressed',String(Number(btn.dataset.selectGoal)===goal.id)));
    renderDexSpotlight(goal);
  }
  container.querySelectorAll('[data-select-goal]').forEach(btn=>btn.addEventListener('click',()=>{
    const goal=byId.get(Number(btn.dataset.selectGoal));if(goal){selectGoal(goal);if(window.matchMedia('(max-width: 850px)').matches)openGoal(goal);}
  }));
  container.querySelectorAll('[data-edit-goal]').forEach(btn=>btn.addEventListener('click',()=>{
    const goal=byId.get(Number(btn.dataset.editGoal));if(goal){selectGoal(goal);openGoal(goal)}
  }));
  container.querySelectorAll('[data-toggle-ot]').forEach(btn=>btn.addEventListener('click',async()=>{
    const goal=byId.get(Number(btn.dataset.toggleOt));if(!goal||btn.disabled)return;
    btn.disabled=true;
    try{
      await patch('/api/goals/'+goal.id,{ot_exception:!goal.ot_exception});
      toast(goal.ot_exception?'Marca de OT retirada':'Marcado: requiere OT ajeno');
      await Promise.all([loadDexList(),updateDexSummary()]);
    }catch(error){toast(error.message);btn.disabled=false}
  }));
  container.querySelectorAll('[data-toggle-home]').forEach(btn=>btn.addEventListener('click',async()=>{
    const goal=byId.get(Number(btn.dataset.toggleHome));if(!goal||btn.disabled)return;
    btn.disabled=true;
    try{
      const nextValue=goal.in_home>=goal.target?0:goal.target;
      await patch('/api/goals/'+goal.id,{in_home:nextValue});
      toast(nextValue?'Marcado En HOME':'Marcado como pendiente');
      await Promise.all([loadDexList(),updateDexSummary()]);
    }catch(error){toast(error.message);btn.disabled=false}
  }));
  renderDexSpotlight(selected);

}
function openGoal(goal){
  modal(`${goal.species}${goal.form_name?' · '+goal.form_name:''}`,`<p class="description" style="margin-bottom:22px">#${String(goal.dex_number).padStart(4,'0')} · ${goal.shiny?'Shiny':'Normal'}. Un objetivo se completa cuando los ejemplares llegan a HOME.</p>
  <form id="goal-form"><div class="form-grid"><div class="field"><label for="g-target">Ejemplares objetivo</label><input id="g-target" class="control" type="number" min="1" max="999" value="${goal.target}" required></div>
  <div class="field"><label for="g-home">Ejemplares en HOME</label><input id="g-home" class="control" type="number" min="0" max="999" value="${goal.in_home}" required></div>
  <div class="field full"><label for="g-lock">Disponibilidad de shiny / forma</label><select id="g-lock" class="control"><option value="unverified">Sin verificar</option><option value="obtainable">Obtenible</option><option value="locked">🔒 Bloqueado actualmente</option></select></div></div>
  <label class="dex-ot-field"><input type="checkbox" id="g-evo" ${goal.pending_evolution?'checked':''}><span><strong>Por evolucionar (EVO)</strong><small>Tengo un ejemplar previo para obtener esta evolución. No suma ejemplares en HOME; se retira al completar el objetivo.</small></span></label>
  <div class="field"><label for="g-own-ot">¿Se puede obtener con mi OT?</label><select id="g-own-ot" class="control">
    <option value="unverified">Sin verificar</option>
    <option value="obtainable">Sí, obtenible con mi OT</option>
    <option value="unobtainable">No obtenible con mi OT</option></select></div>
  <label class="dex-ot-field"><input type="checkbox" id="g-ot" ${goal.ot_exception?'checked':''}><span><strong>Ejemplar de OT ajeno (NOT)</strong><small>Marca independiente de si lo tenés o no en HOME. No significa que esté obtenido.</small></span></label>
  <p class="note">La disponibilidad con OT propio se indica manualmente por ahora. No es lo mismo que el candado de shiny ni que el OT del ejemplar.</p><div class="form-actions"><button type="button" class="btn" id="cancel-goal">Cancelar</button><button type="submit" class="btn btn-primary">Guardar cambios</button></div></form>`);
  $('#g-lock').value=goal.obtainability;
  $('#g-own-ot').value=goal.own_ot_obtainability||'unverified';
  $('#cancel-goal').addEventListener('click',closeModal);
  $('#goal-form').addEventListener('submit',async e=>{
    e.preventDefault();try{await patch('/api/goals/'+goal.id,{target:Number($('#g-target').value),in_home:Number($('#g-home').value),obtainability:$('#g-lock').value,ot_exception:$('#g-ot').checked,own_ot_obtainability:$('#g-own-ot').value,pending_evolution:$('#g-evo').checked});closeModal();toast('Objetivo guardado');await renderDex();}
    catch(error){toast(error.message)}
  });
}


// Fixed species, using the same offline cache as the Dex.
const gameIcons=new Map(Object.entries({
  Red:6,Blue:9,Yellow:25,Gold:250,Silver:249,Crystal:245,
  Ruby:383,Sapphire:382,Emerald:384,FireRed:6,LeafGreen:3,
  Colosseum:196,'XD: Gale of Darkness':249,Diamond:483,Pearl:484,Platinum:487,
  HeartGold:250,SoulSilver:249,Black:643,White:644,'Black 2':10022,'White 2':10023,
  X:716,Y:717,'Omega Ruby':10078,'Alpha Sapphire':10077,Sun:791,Moon:792,
  'Ultra Sun':10155,'Ultra Moon':10156,"Let's Go Pikachu":25,"Let's Go Eevee":133,
  Sword:888,Shield:889,'Brilliant Diamond':10245,'Shining Pearl':10246,
  'Legends: Arceus':493,Scarlet:1007,Violet:1008,'Legends: Z-A':718,
}));
// Imported Bank tasks may use Spanish titles instead of catalog names.
const bankTitles=new Map(Object.entries({
  Rojo:'Red',Azul:'Blue',Amarillo:'Yellow',Oro:'Gold',Plata:'Silver',Cristal:'Crystal',
  Rubí:'Ruby',Zafiro:'Sapphire',Esmeralda:'Emerald','Rojo Fuego':'FireRed','Verde Hoja':'LeafGreen',
  Diamante:'Diamond',Perla:'Pearl',Platino:'Platinum','Oro HeartGold':'HeartGold','Plata SoulSilver':'SoulSilver',
  Negro:'Black',Blanco:'White','Negro 2':'Black 2','Blanco 2':'White 2',
  'Rubí Omega':'Omega Ruby','Zafiro Alfa':'Alpha Sapphire',Sol:'Sun',Luna:'Moon',
  Ultrasol:'Ultra Sun',Ultraluna:'Ultra Moon',Espada:'Sword',Escudo:'Shield',
  'Diamante Brillante':'Brilliant Diamond','Perla Reluciente':'Shining Pearl',
  Escarlata:'Scarlet',Púrpura:'Violet',XD:'XD: Gale of Darkness',
}));
function gameIcon(game){
  game=game.replace(/^Pokémon\s+/i,'').trim();
  game=bankTitles.get(game)||game;
  const id=gameIcons.get(game);
  if(!id)return '';
  return (game==='Colosseum'?[id,197]:[id]).map(n=>{
    const url='https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/'+n+'.png';
    return `<img loading="lazy" src="/api/sprites/image?url=${encodeURIComponent(url)}" width="44" height="44" alt="">`;
  }).join('');
}

async function renderGames(){
  const [games,result]=await Promise.all([request('/api/games'),request('/api/game-saves')]);
  const saves=result.items;
  app.innerHTML=head('JUEGOS Y PARTIDAS','Mis juegos','Marcá los juegos del catálogo y creá todas las partidas que necesites. Cada partida tiene su Shiny Charm.')+
    `<div class="toolbar"><div class="toolbar-left"><input id="game-search" class="control" placeholder="Buscar juego" aria-label="Buscar juego">
    <label class="switch"><input type="checkbox" id="games-active-only" ${state.gamesOnlyActive?'checked':''}> Solo disponibles</label></div></div>
    <div id="game-list" class="game-catalog-list"></div>
    <div class="notice">Las nuevas tareas de Bank utilizarán estas partidas. Las tareas antiguas permanecen intactas y pueden asignarse a una partida cuando quieras.</div>`;
  const holder=$('#game-list');
  function draw(){
    const query=state.gameSearch.trim().toLocaleLowerCase();
    const shown=games.filter(g=>(!state.gamesOnlyActive||g.available)&&g.name.toLocaleLowerCase().includes(query));
    holder.innerHTML=shown.length?shown.map(g=>{
      const own=saves.filter(p=>p.game===g.name);
      return `<section class="game-profile-card"><div class="game-profile-head"><strong class="game-title">${gameIcon(g.name)}${html(g.name)}</strong>
        <label class="switch"><input class="game-available" data-game="${html(g.name)}" type="checkbox" ${g.available?'checked':''}> Disponible</label></div>
        <div class="game-profile-list">${own.map(p=>`<div class="game-save-row"><span class="game-name">${html(p.name)} ${p.shiny_charm?'<span class="tag green">Charm</span>':''}</span>
          <button class="btn btn-small save-edit" data-id="${p.id}" type="button">Editar</button></div>`).join('')}</div>
        ${own.length?'':'<div class="game-empty-caption">Sin partidas configuradas</div>'}
        <div class="hunt-actions"><button class="btn btn-small save-add" data-game="${html(g.name)}" type="button" ${g.available?'':'disabled'}>+ Agregar partida</button></div>
      </section>`;
    }).join(''):'<div class="empty">No se encontraron juegos con estos filtros.</div>';
    holder.querySelectorAll('.game-available').forEach(input=>input.addEventListener('change',async()=>{
      const game=games.find(g=>g.name===input.dataset.game);
      try{await patch('/api/games/'+encodeURIComponent(game.name),{available:input.checked});game.available=Number(input.checked);toast('Juego actualizado');draw();}
      catch(e){input.checked=!input.checked;toast(e.message);}
    }));
    holder.querySelectorAll('.save-add').forEach(b=>b.addEventListener('click',()=>openGameSave(b.dataset.game)));
    holder.querySelectorAll('.save-edit').forEach(b=>b.addEventListener('click',()=>{
      const save=saves.find(p=>p.id===Number(b.dataset.id));if(save)openGameSave(save.game,save);
    }));
  }
  $('#game-search').value=state.gameSearch;
  $('#game-search').addEventListener('input',e=>{state.gameSearch=e.target.value;draw();});
  $('#games-active-only').addEventListener('change',e=>{state.gamesOnlyActive=e.target.checked;draw();});
  draw();
}
function openGameSave(game,save=null){
  const editing=Boolean(save);
  modal(editing?'Editar partida · '+game:'Agregar partida · '+game,`<form id="save-form">
    <div class="field"><label for="save-name">Nombre de la partida</label><input id="save-name" class="control" maxlength="80" required value="${html(save?.name||'Partida principal')}"></div>
    <label class="dex-ot-field"><input id="save-charm" type="checkbox" ${save?.shiny_charm?'checked':''}><span><strong>Shiny Charm en esta partida</strong><small>Esta marca es independiente de otras partidas del mismo juego.</small></span></label>
    <div class="form-actions">${editing?'<button class="btn" type="button" id="save-delete">Eliminar</button>':''}
      <button class="btn" type="button" id="save-cancel">Cancelar</button>
      <button class="btn btn-primary" type="submit">${editing?'Guardar cambios':'Crear partida'}</button></div></form>`);
  $('#save-cancel').addEventListener('click',closeModal);
  if(editing)$('#save-delete').addEventListener('click',async()=>{
    if(!window.confirm('¿Eliminar esta partida? Si tiene tareas Bank, habrá que reasignarlas primero.'))return;
    try{
      const response=await fetch('/api/game-saves/'+save.id,{method:'DELETE'});
      if(!response.ok){let info={};try{info=await response.json();}catch(_){}throw Error(info.detail||'No se pudo eliminar');}
      closeModal();toast('Partida eliminada');await renderGames();
    }catch(error){toast(error.message);}
  });
  $('#save-form').addEventListener('submit',async e=>{
    e.preventDefault();
    const data={name:$('#save-name').value.trim(),shiny_charm:$('#save-charm').checked};
    try{
      if(editing)await patch('/api/game-saves/'+save.id,data);
      else await request('/api/game-saves',{method:'POST',body:JSON.stringify({...data,game})});
      closeModal();toast('Partida guardada');await renderGames();
    }catch(error){toast(error.message);}
  });
}

function bankLinkLabel(task){
  if(!task.goal_id)return '<span class="tiny muted">Solo Bank · Sin vínculo con la Dex</span>';
  const form=task.linked_form_name||'Forma base';
  return `<span class="tiny" title="Vínculo elegido explícitamente">Vinculada a ${task.linked_shiny?'Shiny':'Living'} Dex · #${String(task.linked_dex_number).padStart(4,'0')} · ${html(form)}<small style="display:block">Contabilizados en Dex desde esta tarea: ${Number(task.synced_home||0)}</small></span>`;
}
async function renderBank(){
  const [data,summary,saveResult,gameCatalog]=await Promise.all([request('/api/bank?pending=false'),request('/api/overview'),request('/api/game-saves'),request('/api/games')]);
  state.bankSaves=saveResult.items;
  state.bankGamesCatalog=gameCatalog;
  const unassigned=data.items.filter(task=>task.save_id==null);
  app.innerHTML=head('FECHA LÍMITE · 26 FEB 2027','Plan Pokémon Bank','Lista de tareas por juego. Podés gestionar tareas exclusivas de Bank o vincularlas explícitamente con tu Pokédex.')+
    `<div class="stat-grid">${stat('Ejemplares en HOME',summary.bank.done,summary.bank.total,'De los ejemplares planificados')}${stat('Tareas completadas',data.items.filter(x=>x.in_home>=x.required).length,data.items.length,'Por Pokémon y juego')}${stat('Tareas pendientes',summary.bank.open_tasks,data.items.length,'Se muestran sin completar')}</div>
    <div class="toolbar"><div class="toolbar-left"><button class="btn btn-primary" id="bank-new-task" type="button">+ Agregar tarea</button>${unassigned.length?`<button class="btn" id="bank-assign-save" type="button">Asignar tareas sin partida (${nf.format(unassigned.length)})</button>`:''}<select id="bank-game" class="control select" aria-label="Filtrar por juego"><option value="">Todos los juegos</option>${data.games.map(x=>`<option value="${html(x.game)}">${html(x.game)}</option>`).join('')}</select>
    <select id="bank-save-filter" class="control select" aria-label="Filtrar por partida"></select>
    <label class="switch"><input id="bank-show-all" type="checkbox" ${state.bankAll?'checked':''}> Mostrar completadas</label></div></div>
    <div id="bank-table"></div><div class="notice"><strong>Bank es una lista de tareas:</strong> una tarea sin vínculo no cambia la Dex. En tareas vinculadas, transferir ejemplares a HOME actualiza la colección únicamente con OT propio o, si son ajenos, cuando el objetivo esté marcado «No obtenible con mi OT». Las cantidades se concilian sin duplicar al guardar y nunca se suman por capturar.</div>`;
  const gameFilter=$('#bank-game'),saveFilter=$('#bank-save-filter');
  function renderSaveFilter(){
    const saves=state.bankSaves.filter(save=>!state.bankGame||save.game===state.bankGame);
    if(state.bankSaveFilter!=='0'&&!saves.some(save=>String(save.id)===state.bankSaveFilter)){
      state.bankSaveFilter='';
    }
    saveFilter.innerHTML='<option value="">Todas las partidas</option><option value="0">Sin partida asignada</option>'+
      saves.map(save=>`<option value="${save.id}">${html(save.game)} · ${html(save.name)}</option>`).join('');
    saveFilter.value=state.bankSaveFilter;
  }
  gameFilter.value=state.bankGame;
  renderSaveFilter();
  gameFilter.addEventListener('change',e=>{
    state.bankGame=e.target.value;
    state.bankSaveFilter='';
    renderSaveFilter();
    loadBankTable();
  });
  saveFilter.addEventListener('change',e=>{state.bankSaveFilter=e.target.value;loadBankTable()});
  $('#bank-show-all').addEventListener('change',e=>{state.bankAll=e.target.checked;loadBankTable()});
  $('#bank-new-task').addEventListener('click',()=>openBankTask());
  $('#bank-assign-save')?.addEventListener('click',()=>openBankSaveAssignment(unassigned));
  await loadBankTable();
}
function openBankSaveAssignment(unassigned){
  // Las tareas importadas conservan su juego original: nunca se las asigna
  // silenciosamente, ni se cambia su juego al seleccionar una partida.
  const counts=new Map();
  for(const item of unassigned)counts.set(item.game,(counts.get(item.game)||0)+1);
  const choices=state.bankSaves.filter(save=>save.game_available && counts.has(save.game));
  const games=[...new Set(choices.map(save=>save.game))];
  modal('Asignar tareas anteriores a una partida',
    `<p class="description">Solo se asignarán tareas que todavía no tengan partida. No se modifican cantidades, OT, vínculos con la Dex ni datos de transferencias.</p>
      <form id="bank-assign-form">
      <div class="form-grid">
        <div class="field"><label for="assign-bank-game">Juego</label><select id="assign-bank-game" class="control" required>
          <option value="">Elegí un juego</option>${games.map(game=>`<option value="${html(game)}">${html(game)}</option>`).join('')}
        </select></div>
        <div class="field"><label for="assign-bank-save">Partida de destino</label><select id="assign-bank-save" class="control" required disabled>
          <option value="">Elegí primero un juego</option></select></div>
      </div>
      <p class="note" id="bank-assign-count">Elegí el juego para ver cuántas tareas se asignarán.</p>
      ${!games.length?'<p class="note">No hay partidas disponibles para esos juegos. Creá una partida desde Juegos y partidas.</p>':''}
      <div class="form-actions"><button id="assign-bank-cancel" type="button" class="btn">Cancelar</button>
        <button id="assign-bank-submit" type="submit" class="btn btn-primary" disabled>Asignar tareas</button></div>
      </form>`,{dismissOnBackdropOrEscape:false});
  const gameSelect=$('#assign-bank-game'),saveSelect=$('#assign-bank-save'),submit=$('#assign-bank-submit');
  gameSelect.addEventListener('change',()=>{
    const game=gameSelect.value;
    const saves=choices.filter(save=>save.game===game);
    saveSelect.disabled=!saves.length;
    submit.disabled=!saves.length;
    saveSelect.innerHTML='<option value="">Elegí una partida</option>'+saves.map(save=>
      `<option value="${save.id}">${html(save.name)}</option>`).join('');
    $('#bank-assign-count').textContent=game?`Se asignarán ${nf.format(counts.get(game)||0)} tareas sin partida de ${game}. Las tareas de otros juegos no cambiarán.`:'Elegí el juego para ver cuántas tareas se asignarán.';
  });
  $('#assign-bank-cancel').addEventListener('click',closeModal);
  $('#bank-assign-form').addEventListener('submit',async event=>{
    event.preventDefault();
    const game=gameSelect.value,saveId=Number(saveSelect.value);
    const chosen=choices.find(save=>save.id===saveId&&save.game===game);
    const count=counts.get(game)||0;
    if(!chosen||!count){toast('Seleccioná una partida válida del mismo juego');return;}
    if(!window.confirm(`¿Asignar ${count} tareas sin partida de ${game} a «${chosen.name}»?`))return;
    submit.disabled=true;
    try{
      const result=await request('/api/bank/assign-save',{
        method:'POST',body:JSON.stringify({game,save_id:saveId})});
      closeModal();toast(`${nf.format(result.assigned)} tareas asignadas a ${chosen.name}`);
      await renderBank();
    }catch(error){submit.disabled=false;toast(error.message);}
  });
}

const foldedCards=loadFoldedCards();
function loadFoldedCards(){
  try{
    const keys=JSON.parse(localStorage.getItem('optpoke.foldedCards'));
    if(Array.isArray(keys))return new Set(keys.filter(key=>typeof key==='string'));
  }catch{} // Storage may be disabled or contain invalid JSON.
  return new Set();
}
function saveFoldedCards(){
  try{localStorage.setItem('optpoke.foldedCards',JSON.stringify([...foldedCards]));}
  catch{} // Folding still works in memory.
}
function setupCardFolding(root){
  const cards=Array.from(root.querySelectorAll('[data-fold]'));
  if(!cards.length)return;
  const all=document.createElement('button');
  all.type='button';
  all.className='btn btn-small fold-all';
  if(cards.length>1)root.prepend(all);
  function syncLabel(){
    all.textContent=cards.every(card=>foldedCards.has(card.dataset.fold))?'Expandir todas':'Minimizar todas';
  }
  const controls=cards.map(card=>{
    const header=card.firstElementChild;
    const button=document.createElement('button');
    button.type='button';
    button.className='btn btn-small fold-card';
    header.append(button);
    function setFolded(folded){
      if(folded)foldedCards.add(card.dataset.fold);
      else foldedCards.delete(card.dataset.fold);
      card.classList.toggle('is-folded',folded);
      if(card.dataset.hunt)updateShortcutTargets();
      button.setAttribute('aria-expanded',String(!folded));
      button.textContent=folded?'Expandir':'Minimizar';
      button.setAttribute('aria-label',button.textContent+' '+header.querySelector('h2').textContent);
    }
    setFolded(foldedCards.has(card.dataset.fold));
    button.addEventListener('click',()=>{
      setFolded(!foldedCards.has(card.dataset.fold));
      saveFoldedCards();
      syncLabel();
    });
    return setFolded;
  });
  all.addEventListener('click',()=>{
    const fold=cards.some(card=>!foldedCards.has(card.dataset.fold));
    controls.forEach(setFolded=>setFolded(fold));
    saveFoldedCards();
    syncLabel();
  });
  syncLabel();
}

async function loadBankTable(){
  const query=new URLSearchParams({game:state.bankGame,pending:String(!state.bankAll)});
  if(state.bankSaveFilter!=='')query.set('save_id',state.bankSaveFilter);
  const result=await request('/api/bank?'+query);
  const root=$('#bank-table');if(!root)return;
  if(!result.items.length){
    root.innerHTML='<div class="empty"><div class="empty-icon">◴</div><strong>No hay tareas con este filtro</strong>Podés agregar una tarea o cambiar el filtro.</div>';
    return;
  }
  const groups=Object.groupBy?Object.groupBy(result.items,x=>x.game):result.items.reduce((a,x)=>((a[x.game]??=[]).push(x),a),{});
  root.innerHTML=Object.entries(groups).map(([game,items])=>{
    const status=result.games.find(x=>x.game===game);
    return `<div class="panel" data-fold="bank-${html(game)}"><div class="panel-header"><div><h2 class="bank-game-title">${gameIcon(game)}${html(game)} <span class="tiny">· ${items.length} tareas</span></h2><div class="tiny">Estado del juego</div></div>
    <div class="game-checks"><label class="toggle-line"><input class="bank-flag" type="checkbox" data-game="${html(game)}" data-field="started" ${status?.started?'checked':''}> Comenzado</label><label class="toggle-line"><input class="bank-flag" type="checkbox" data-game="${html(game)}" data-field="prepared" ${status?.prepared?'checked':''}> Preparado</label></div></div>
    <div class="table-wrap"><table class="data-table"><thead><tr><th>Pokémon</th><th>Relación con Pokédex</th><th>Notas / método</th><th>Objetivo</th><th>Capturados</th><th>En HOME</th><th></th></tr></thead><tbody>
    ${items.map(t=>`<tr data-bank-id="${t.id}"><td><div class="name-strong">${html(t.pokemon)}</div><div class="row-sub">${html(t.form_name||'Forma base')} · ${t.shiny?'Shiny':'Normal'}${t.ot_origin==='own'?' · Mi OT':t.ot_origin==='other'?' · OT ajeno':' · OT sin indicar'} · ${t.save_name?html(t.save_name):'Sin partida asignada'}</div></td>
    <td>${bankLinkLabel(t)}</td><td class="muted">${html(t.comments||'—')}</td><td>${t.required}</td><td><input class="tiny-input bank-caught" type="number" min="0" max="${t.required}" value="${t.caught}" aria-label="Capturados ${html(t.pokemon)}"></td>
    <td><input class="tiny-input bank-home" type="number" min="0" max="${t.required}" value="${t.in_home}" aria-label="HOME ${html(t.pokemon)}"></td>
    <td><button class="btn btn-small bank-save" type="button">Guardar</button> <button class="btn btn-small bank-edit" type="button">Editar</button></td></tr>`).join('')}</tbody></table></div></div>`;
  }).join('');
  setupCardFolding(root);
  const byId=new Map(result.items.map(item=>[item.id,item]));
  root.querySelectorAll('.bank-save').forEach(btn=>btn.addEventListener('click',async()=>{
    const row=btn.closest('tr');const id=Number(row.dataset.bankId);
    try{await patch('/api/bank/'+id,{caught:Number($('.bank-caught',row).value),in_home:Number($('.bank-home',row).value)});toast('Tarea actualizada');await renderBank();}
    catch(error){toast(error.message)}
  }));
  root.querySelectorAll('.bank-edit').forEach(btn=>btn.addEventListener('click',()=>{
    const id=Number(btn.closest('tr').dataset.bankId);
    if(byId.has(id))openBankTask(byId.get(id));
  }));
  root.querySelectorAll('.bank-flag').forEach(el=>el.addEventListener('change',async()=>{
    try{await patch('/api/bank-games/'+encodeURIComponent(el.dataset.game),{[el.dataset.field]:el.checked});toast('Estado del juego guardado');}
    catch(error){toast(error.message)}
  }));
}
function openBankTask(task=null){
  const editing=Boolean(task);
  // A Bank task can be planned before the game is owned or a save exists.
  // Game choices come from the catalog, never free-text titles.
  const catalogNames=state.bankGamesCatalog.map(g=>g.name);
  const gameNames=task?.game&&!catalogNames.includes(task.game)
    ? [...catalogNames,task.game] : catalogNames;
  const gameOptions=gameNames.map(game=>
    `<option value="${html(game)}" ${game===task?.game?'selected':''}>${html(game)}</option>`).join('');
  modal(editing?'Editar tarea de Bank':'Nueva tarea de Bank',
    `<form id="bank-task-form"><div class="form-grid">
    <div class="field"><label for="bt-game">Juego</label><select id="bt-game" class="control" required><option value="">Elegí un juego</option>${gameOptions}</select></div>
    <div class="field"><label for="bt-save">Partida (opcional)</label><select id="bt-save" class="control"><option value="">Sin partida asignada</option></select></div>
    <div class="field"><label for="bt-pokemon">Pokémon</label><input id="bt-pokemon" class="control" maxlength="100" required value="${html(task?.pokemon||'')}"></div>
    <div class="field"><label for="bt-form">Forma (opcional)</label><input id="bt-form" class="control" maxlength="100" value="${html(task?.form_name||'')}"></div>
    <div class="field"><label for="bt-required">Cantidad objetivo</label><input id="bt-required" type="number" class="control" min="1" max="999" required value="${task?.required||1}"></div>
    <div class="field"><label for="bt-caught">Capturados</label><input id="bt-caught" type="number" class="control" min="0" max="999" required value="${task?.caught||0}"></div>
    <div class="field"><label for="bt-home">Transferidos a HOME</label><input id="bt-home" type="number" class="control" min="0" max="999" required value="${task?.in_home||0}"></div>
    <div class="field"><label><input id="bt-shiny" type="checkbox" ${!task||task.shiny?'checked':''}> Shiny</label></div>
    <div class="field"><label for="bt-ot-origin">OT del ejemplar</label>
      <select id="bt-ot-origin" class="control">
        <option value="unspecified">Sin indicar</option>
        <option value="own">Propio</option>
        <option value="other">Ajeno</option></select></div>
    <div class="field full"><label for="bt-comments">Notas / método</label><textarea id="bt-comments" class="control" rows="3" maxlength="1000">${html(task?.comments||'')}</textarea></div>
    </div>
    <label class="dex-ot-field"><input id="bt-linked" type="checkbox" ${task?.goal_id?'checked':''}><span><strong>Vincular a Shiny/Living Dex</strong><small>Desmarcado = Solo Bank. La vinculación es opcional. Solo una transferencia efectiva (En HOME), con OT elegible, puede actualizar la Dex.</small></span></label>
    <div id="bt-link-fields" class="field" style="margin-top:12px">
      <label for="bt-link-search">Buscar objetivo existente en la Pokédex</label>
      <div style="display:flex;gap:8px"><input id="bt-link-search" class="control" maxlength="100" value="${html(task?.pokemon||'')}" placeholder="Nombre o n.º de Pokédex"><button id="bt-find" type="button" class="btn">Buscar</button></div>
      <label for="bt-goal">Seleccioná especie, forma y tipo</label>
      <select id="bt-goal" class="control"><option value="">Elegí un objetivo...</option>${task?.goal_id?`<option value="${task.goal_id}" selected>${html(task.linked_species)} · ${html(task.linked_form_name||'Forma base')} · ${task.linked_shiny?'Shiny':'Normal'}</option>`:''}</select>
      <p class="note" id="bt-link-note">Solo se muestran objetivos existentes de la colección elegida (Shiny/Normal).</p>
    </div>
    <div class="form-actions">${editing?'<button type="button" class="btn" id="bt-delete">Eliminar tarea</button>':''}<button type="button" class="btn" id="bt-cancel">Cancelar</button><button class="btn btn-primary" type="submit">${editing?'Guardar cambios':'Agregar tarea'}</button></div>
    </form>`,{dismissOnBackdropOrEscape:false});
  $('#bt-ot-origin').value=task?.ot_origin|| (task?.ot_exception?'other':'unspecified');
  const gameSelect=$('#bt-game'),saveSelect=$('#bt-save');
  function renderSaveChoices(preferred=null){
    const game=gameSelect.value;
    const availableSaves=state.bankSaves.filter(p=>p.game===game && (p.game_available||p.id===task?.save_id));
    saveSelect.innerHTML='<option value="">Sin partida asignada</option>'+availableSaves.map(p=>
      `<option value="${p.id}">${html(p.name)}</option>`).join('');
    if(preferred!=null&&availableSaves.some(p=>p.id===preferred))saveSelect.value=String(preferred);
    saveSelect.disabled=!availableSaves.length;
  }
  gameSelect.addEventListener('change',()=>renderSaveChoices());
  renderSaveChoices(task?.save_id);
  const linked=$('#bt-linked'), fields=$('#bt-link-fields'), selection=$('#bt-goal');
  function showLink(){fields.classList.toggle('hidden',!linked.checked);}
  linked.addEventListener('change',showLink);showLink();
  $('#bt-cancel').addEventListener('click',closeModal);
  $('#bt-find').addEventListener('click',async()=>{
    const term=$('#bt-link-search').value.trim();
    if(term.length<2){toast('Escribí al menos dos caracteres para buscar');return;}
    try{
      const params=new URLSearchParams({search:term,shiny:String($('#bt-shiny').checked)});
      const response=await request('/api/bank/goal-options?'+params);
      const candidates=response.items;
      selection.innerHTML='<option value="">Elegí un objetivo...</option>'+candidates.map(g=>
        `<option value="${g.goal_id}" data-species="${html(g.species)}" data-form="${html(g.form_name||'')}" data-shiny="${g.shiny}">#${String(g.dex_number).padStart(4,'0')} · ${html(g.species)} · ${html(g.form_name||'Forma base')} · ${g.shiny?'Shiny':'Normal'}</option>`).join('');
      $('#bt-link-note').textContent=candidates.length?`${candidates.length} resultados (máximo 40). Elegí uno para completar especie y forma.`:'Sin resultados: podés dejar la tarea como Solo Bank.';
    }catch(error){toast(error.message)}
  });
  selection.addEventListener('change',()=>{
    const selected=selection.selectedOptions[0];
    if(!selected?.value||!selected.dataset.species)return;
    $('#bt-pokemon').value=selected.dataset.species;
    $('#bt-form').value=selected.dataset.form||'';
    $('#bt-shiny').checked=selected.dataset.shiny==='1';
  });
  if(editing){
    $('#bt-delete').addEventListener('click',async()=>{
      if(!window.confirm('¿Eliminar esta tarea de Bank? Las transferencias sincronizadas con la Dex se recalcularán.'))return;
      try{
        const resp=await fetch('/api/bank/'+task.id,{method:'DELETE'});
        if(!resp.ok)throw Error('No se pudo eliminar la tarea ('+resp.status+')');
        closeModal();toast('Tarea eliminada');await renderBank();
      }catch(error){toast(error.message)}
    });
  }
  $('#bank-task-form').addEventListener('submit',async event=>{
    event.preventDefault();
    if(linked.checked&&!selection.value){toast('Seleccioná un objetivo o desmarcá el vínculo para usar Solo Bank');return;}
    const game=gameSelect.value;
    const selectedSave=state.bankSaves.find(p=>p.id===Number(saveSelect.value));
    if(!game){toast('Elegí un juego del catálogo');return;}
    if(selectedSave&&selectedSave.game!==game){toast('La partida debe pertenecer al juego elegido');return;}
    const data={
      game,save_id:selectedSave?.id||null,pokemon:$('#bt-pokemon').value.trim(),
      form_name:$('#bt-form').value.trim()||null,comments:$('#bt-comments').value.trim(),
      shiny:$('#bt-shiny').checked,ot_origin:$('#bt-ot-origin').value,
      required:Number($('#bt-required').value),caught:Number($('#bt-caught').value),
      in_home:Number($('#bt-home').value),goal_id:linked.checked?Number(selection.value):null
    };
    try{
      if(editing)await patch('/api/bank/'+task.id,data);
      else await request('/api/bank',{method:'POST',body:JSON.stringify(data)});
      closeModal();toast(editing?'Tarea actualizada':'Tarea agregada');await renderBank();
    }catch(error){toast(error.message)}
  });
}
const huntSelections=new Map();
let keyboardHuntId=null;

async function linkHuntSave(hunt){
  try{
    const {items}=await request('/api/game-saves');
    const saves=items.filter(save=>(!hunt.game||save.game===hunt.game)&&
      !hunt.instances.some(row=>row.save_id===save.id));
    if(!saves.length){toast('Creá una partida compatible en Juegos y partidas');return;}
    const pending=hunt.instances.find(row=>row.save_id===0)?.attempts||0;
    modal('Vincular partida · '+hunt.pokemon,`<form id="link-hunt">
      <div class="field"><label for="hunt-save">Partida${hunt.game?'':' (define el juego de la cacería)'}</label>
      <select class="control" id="hunt-save" required><option value="">Elegí una partida</option>
      ${saves.map(save=>`<option value="${save.id}">${html(save.game)} · ${html(save.name)}</option>`).join('')}</select></div>
      ${pending?`<p><label><input type="checkbox" id="hunt-history"> Asignar los ${nf.format(pending)} intentos sin partida y conservar su probabilidad</label></p><p class="note">Dejá la casilla vacía para empezar esta partida en cero.</p>`:''}
      <div class="form-actions"><button class="btn" type="button" id="cancel-link">Cancelar</button><button class="btn btn-primary">Vincular</button></div></form>`);
    $('#cancel-link').addEventListener('click',closeModal);
    $('#link-hunt').addEventListener('submit',async event=>{
      event.preventDefault();
      const save_id=Number($('#hunt-save').value);
      try{
        await request(`/api/hunts/${hunt.id}/instances`,{method:'POST',
          body:JSON.stringify({save_id,assign_history:Boolean($('#hunt-history')?.checked)})});
        huntSelections.set(hunt.id,save_id);
        closeModal();
        await renderHunts();
      }catch(error){toast(error.message);}
    });
  }catch(error){toast(error.message);}
}

/** Mostrar fases conocidas con especie opcional y nota sin inferencias. */
function phaseLog(hunt){
  const entries=hunt.phases.slice().reverse().map(phase=>{
    const time=phase.recorded_at?new Date(phase.recorded_at).toLocaleString('es-UY'):'Sin fecha';
    const species=phase.species?` · Shiny: <strong>${html(phase.species)}</strong>`:'';
    const note=phase.note?` · ${html(phase.note)}`:'';
    return `<li><div><strong>Intento ${nf.format(phase.at_attempt)}</strong>${species}${note||(!species?' · Sin especie ni nota':'')}
      <small>Registro · ${html(time)}</small></div>
      <button type="button" class="btn btn-small" data-delete-phase="${phase.id}" aria-label="Eliminar phase del intento ${phase.at_attempt}">Eliminar</button></li>`;
  }).join('');
  const missing=hunt.unknown_phases?`<p class="note">Sin intento conocido · ${nf.format(hunt.unknown_phases)}
    <button type="button" class="btn btn-small" data-delete-phase="unknown">Eliminar una</button></p>`:'';
  return `<details class="phase-log" data-log="${hunt.id}"><summary>Historial de phases</summary>
    ${entries?`<ul>${entries}</ul>`:''}${missing}${hunt.recorded_phases?'':'<p class="note">Todavía no hay phases.</p>'}</details>`;
}

function bindCounter(button,step){
  let timer=null,held=false;
  function stop(){
    clearTimeout(timer);
    timer=null;
    window.removeEventListener('blur',stop);
  }
  async function repeat(){
    held=true;
    if(!button.isConnected||!await step()){stop();return;}
    if(timer!==null)timer=setTimeout(repeat,100);
  }
  button.addEventListener('pointerdown',event=>{
    if(event.button!==0||!event.isPrimary)return;
    held=false;
    button.setPointerCapture(event.pointerId);
    window.addEventListener('blur',stop);
    timer=setTimeout(repeat,400);
  });
  for(const name of ['pointerup','pointercancel','lostpointercapture'])button.addEventListener(name,stop);
  button.addEventListener('contextmenu',event=>event.preventDefault());
  button.addEventListener('click',event=>{
    if(!held||event.detail===0)step();
    held=false;
  });
}

function updateShortcutTargets(){
  const buttons=Array.from(document.querySelectorAll('[data-key-target]'));
  const visible=buttons.filter(button=>!button.closest('.is-folded'));
  for(const button of buttons){
    const selected=visible.length===1?visible[0]===button:Number(button.dataset.keyTarget)===keyboardHuntId;
    button.setAttribute('aria-pressed',String(selected));
    button.textContent=selected?'Tecla activa · '+shortcutLabel():'Usar teclado';
    button.classList.toggle('btn-primary',selected);
  }
}

async function deleteHunt(hunt,card,button){
  const title=[hunt.pokemon,hunt.game,hunt.method].filter(Boolean).join(' · ');
  if(!confirm(`¿Eliminar la cacería de ${title}?\n\nSe borrarán todos sus intentos (${nf.format(hunt.attempts)}), cadenas y phases (${nf.format(hunt.recorded_phases)}). Las partidas se conservan. Esta acción es irreversible.`))return;
  button.disabled=true;
  try{
    await request('/api/hunts/'+hunt.id,{method:'DELETE'});
    huntSelections.delete(hunt.id);
    foldedCards.delete(card.dataset.fold);
    saveFoldedCards();
    if(keyboardHuntId===hunt.id)keyboardHuntId=null;
    if(state.page==='hunts')await renderHunts();
    toast('Cacería eliminada');
  }catch(error){button.disabled=false;toast(error.message);}
}

async function renderHunts(){
  const openLogs=new Set(Array.from(document.querySelectorAll('.phase-log[open]'),log=>log.dataset.log));
  const hunts=await request('/api/hunts');
  app.innerHTML=head('SEGUIMIENTO DE INTENTOS','Cacerías','Contador y probabilidad acumulada. Las phases registran shiny que no eran el objetivo.',`<button id="new-hunt" class="btn btn-primary">+ Nueva cacería</button>`)+
    `<div class="section-title">Cacerías registradas <span class="tiny">${hunts.length} cacerías</span></div><div class="hunt-list" id="hunt-list"></div>
    ${hunts.some(hunt=>hunt.sos_chains)?'<div class="notice">En SOS, sumá un intento por cada aliado que aparece. La probabilidad es la de obtener un shiny entre los aliados, independientemente de su especie. Reiniciá la cadena cuando termine el combate.</div>':''}`;
  $('#new-hunt').addEventListener('click',createHuntModal);
  if(!hunts.length){$('#hunt-list').innerHTML='<div class="empty"><div class="empty-icon">◉</div><strong>Todavía no hay cacerías</strong>Creá una o importá ShinyHunts.xlsm.</div>';return;}
  $('#hunt-list').innerHTML=hunts.map(h=>`<div class="hunt-card" data-hunt="${h.id}" data-fold="hunt-${h.id}"><div class="hunt-card-top"><div><div class="kicker">${h.status==='active'?'● ACTIVA':h.status==='completed'?'✓ COMPLETADA':'○ PAUSADA'}</div><h2>${html(h.pokemon)}</h2><div class="tiny">${html(h.method||'Método sin especificar')}${h.game?' · '+html(h.game):''}</div></div><span class="tag ${h.status==='completed'?'green':''}">${nf.format(h.recorded_phases)} ${h.recorded_phases===1?'phase':'phases'}</span></div>
    <div class="hunt-actions"><select class="control" data-instance aria-label="Partida para los intentos"></select><button class="btn btn-small" data-action="instance">Vincular partida</button></div>
    <div class="counter-area"><button class="btn counter-action" data-delta="-1" aria-label="Restar intento">−</button><div class="counter-details"><div class="big-counter"></div><div class="tiny" data-total>${nf.format(h.attempts)} INTENTOS EN TOTAL</div></div><button class="btn btn-primary counter-action" data-delta="1" aria-label="Sumar intento">+</button></div>
    <div class="hunt-meta"><span class="tag"><span>Probabilidad global:</span><strong data-global>${percent(h.cumulative)}</strong></span><span class="tag" data-phase-odds></span><span class="tag" data-instance-odds></span>${h.seconds_per_attempt?`<span class="tag" data-time>Tiempo estimado invertido: ${Math.round(h.attempts*h.seconds_per_attempt/60)} min</span>`:''}${h.shiny_found?'<span class="tag green">Shiny objetivo obtenido</span>':''}</div>
    <div class="hunt-actions"><button data-action="phase" class="btn btn-small">✧ Registrar phase</button><button data-action="edit" class="btn btn-small">Editar intentos / tiempos</button><button data-action="state" class="btn btn-small">${h.status==='active'?'Pausar':h.status==='completed'?'Marcar activa':'Reanudar'}</button><button data-action="complete" class="btn btn-small">Marcar completada</button>
      <button type="button" data-action="delete" class="btn btn-small">Eliminar cacería</button>
    </div>${phaseLog(h)}</div>`).join('');
  setupCardFolding($('#hunt-list'));
  $('#hunt-list').querySelectorAll('[data-hunt]').forEach(card=>{
    const hunt=hunts.find(x=>x.id===Number(card.dataset.hunt));
    const selector=card.querySelector('[data-instance]');
    card.querySelector('.phase-log').open=openLogs.has(String(hunt.id));
    if(hunt.status==='active'){
      const target=document.createElement('button');
      target.className='btn btn-small';
      target.dataset.keyTarget=String(hunt.id);
      target.addEventListener('click',()=>{
        keyboardHuntId=hunt.id;
        updateShortcutTargets();
        target.blur();
      });
      selector.parentElement.append(target);
    }
    if(hunt.sos_chains||hunt.radar_chains){
      selector.parentElement.insertAdjacentHTML('beforeend','<button class="btn btn-small" data-action="reset-chain">Reiniciar cadena</button>');
    }
    function populateInstances(saveId){
      selector.innerHTML=hunt.instances.map(row=>`<option value="${row.save_id}">${html(row.name)} · ${nf.format(row.attempts)}</option>`).join('');
      if(hunt.instances.some(row=>row.save_id===saveId))selector.value=String(saveId);
    }
    populateInstances(huntSelections.get(hunt.id));
    const selected=()=>hunt.instances.find(row=>row.save_id===Number(selector.value));
    function showInstance(){
      const row=selected();
      card.querySelector('[data-total]').textContent=nf.format(hunt.attempts)+' INTENTOS EN TOTAL';
      card.querySelector('[data-global]').textContent=percent(hunt.cumulative);
      const phaseOdds=hunt.phase_cumulative==null?'Sin datos suficientes':percent(hunt.phase_cumulative);
      const attempts=hunt.phase_attempts==null?'':` · ${nf.format(hunt.phase_attempts)} intentos`;
      card.querySelector('[data-phase-odds]').textContent=`Phase actual: ${phaseOdds}${attempts}`;
      if(hunt.seconds_per_attempt)card.querySelector('[data-time]').textContent=
        `Tiempo estimado invertido: ${Math.round(hunt.attempts*hunt.seconds_per_attempt/60)} min`;
      huntSelections.set(hunt.id,row.save_id);
      card.querySelector('.big-counter').textContent=nf.format(row.attempts);
      const odds=card.querySelector('[data-instance-odds]');
      if(hunt.radar_chains){
        const scanning=row.chain===40;
        card.querySelector('.big-counter').textContent=scanning?nf.format(row.scans):row.chain+' / 40';
        card.querySelector('[data-total]').textContent=(scanning?'USOS DEL RADAR · CADENA 40':'ENCUENTROS')+' · '+nf.format(hunt.attempts)+' INTENTOS EN TOTAL';
        odds.textContent=`Probabilidad acumulada · ${percent(row.cumulative)} · ${scanning?'Próximo uso':'Próximo encuentro'} ≈ ${percent(row.next_probability)} (4 parches, sin bonus de captura)`;
        card.querySelector('[data-action="reset-chain"]').disabled=!row.chain||hunt.status!=='active';
      }else if(hunt.sos_chains){
        odds.textContent=`Probabilidad acumulada · ${percent(row.cumulative)} · Cadena: ${row.chain} · Próximo aliado: ≈ 1/${nf.format(Math.round(1/row.next_probability))} (${row.next_rolls} tiradas)`;
        card.querySelector('[data-action="reset-chain"]').disabled=row.chain===0;
      }else{
        const rate=hunt.dv_cross?nf.format(1/row.probability)+' por huevo':row.probability?nf.format(Math.round(1/row.probability)):'?';
        odds.textContent=`Probabilidad acumulada · ${percent(row.cumulative)} · 1 / ${rate}`;
      }
    }
    selector.addEventListener('change',showInstance);
    showInstance();
    let queue=Promise.resolve();
    function changeCount(delta){
      const saveId=Number(selector.value);
      queue=queue.then(async()=>{
        if(!card.isConnected||Number(selector.value)!==saveId)return false;
        if(delta<0&&selected().attempts===0)return false;
        try{
          const updated=await patch('/api/hunts/'+hunt.id,{delta,save_id:saveId});
          Object.assign(hunt,updated);
          populateInstances(Number(selector.value));
          showInstance();
          return Number(selector.value)===saveId;
        }catch(error){toast(error.message);return false;}
      });
      return queue;
    }
    card.querySelectorAll('[data-delete-phase]').forEach(button=>{
      button.addEventListener('click',async()=>{
        const id=button.dataset.deletePhase;
        const phase=hunt.phases.find(item=>String(item.id)===id);
        const description=phase?`del intento ${phase.at_attempt} (${phase.note||'sin nota'})`:'sin intento conocido';
        if(!window.confirm(`¿Eliminar una phase ${description} de ${hunt.pokemon}?`))return;
        button.disabled=true;
        await queue;
        try{
          const target=phase?id:`unknown?expected=${hunt.unknown_phases}`;
          await request(`/api/hunts/${hunt.id}/phases/${target}`,{method:'DELETE'});
          await renderHunts();
          toast('Phase eliminada');
        }catch(error){button.disabled=false;toast(error.message);}
      });
    });
    card.querySelectorAll('[data-delta]').forEach(button=>{
      button.disabled=hunt.status!=='active';
      if(!button.disabled)bindCounter(button,()=>changeCount(Number(button.dataset.delta)));
    });
    card.querySelectorAll('[data-action]').forEach(b=>b.addEventListener('click',async()=>{
      const action=b.dataset.action;
      await queue;
      if(action==='delete')return deleteHunt(hunt,card,b);
      if(action==='reset-chain'){
        if(!confirm('¿Reiniciar la cadena de esta partida? Se mantienen los intentos y las probabilidades acumuladas.'))return;
        try{
          Object.assign(hunt,await patch('/api/hunts/'+hunt.id,{reset_chain:true,save_id:selected().save_id}));
          showInstance();
        }catch(error){toast(error.message);}
        return;
      }
      if(action==='instance')return linkHuntSave(hunt);
      if(action==='edit')return editHuntModal({...hunt,...selected(),id:hunt.id});
      if(action==='phase')return phaseModal(hunt);
      try{if(action==='state')await patch('/api/hunts/'+hunt.id,{status:hunt.status==='active'?'paused':'active'});
      else await patch('/api/hunts/'+hunt.id,{status:'completed',shiny_found:true});await renderHunts();}
      catch(e){toast(e.message)}
    }));
  });
  updateShortcutTargets();
}
async function createHuntModal(){
  let catalog,profiles;
  try{
    [catalog,profiles]=await Promise.all([request('/api/hunts/methods'),request('/api/game-saves')]);
  }catch(error){toast(error.message);return;}
  if(state.page!=='hunts')return;
  modal('Nueva cacería',`<form id="hunt-form"><div class="form-grid"><div class="field full"><label>Pokémon</label><input id="h-name" class="control" placeholder="Ej. Tapu Koko" maxlength="100" required></div>
    <div class="field"><label for="h-game">Juego</label><select id="h-game" class="control" required><option value="">Elegí un juego</option>${catalog.map(item=>`<option>${html(item.game)}</option>`).join('')}</select></div>
    <div class="field"><label for="h-method">Método</label><select id="h-method" class="control" required disabled></select></div>
    <div class="field full" id="h-custom"><label for="h-label">Nombre del método (opcional)</label><input id="h-label" class="control" maxlength="100" placeholder="Ej. Resets"></div>
    <div class="field full"><label for="h-profile">Partida (opcional)</label><select id="h-profile" class="control"><option value="">Sin partida asignada</option></select></div>
    <div class="field full hidden" id="h-settings">
      <label id="h-charm-label"><input type="checkbox" id="h-charm"> Shiny Charm</label>
      <div id="h-cross-field" class="hidden"><label for="h-cross">Progenitor con los DVs y proporción de la especie de la cría</label><select class="control" id="h-cross"></select></div>
      <small id="h-rule"></small>
    </div>
    <div class="field"><label>Probabilidad: 1 entre…</label><input id="h-denom" class="control" type="number" min="1" step="any" value="4096" required></div>
    <div class="field"><label>Segundos por intento (opcional)</label><input id="h-seconds" class="control" type="number" min="0.01" step="any" placeholder="Ej. 35"></div></div>
    <div class="form-actions"><button type="button" id="cancel-hunt" class="btn">Cancelar</button><button type="submit" class="btn btn-primary">Crear</button></div></form>`);
  const game=$('#h-game'),method=$('#h-method'),profile=$('#h-profile');
  const charm=$('#h-charm'),denominator=$('#h-denom');
  let methods=[],customOdds=denominator.value;
  function updateOdds(){
    const rule=methods.find(item=>item.key===method.value);
    const crosses=rule?.crosses;
    const preset=Boolean(rule?.denominator||crosses);
    $('#h-cross-field').classList.toggle('hidden',!crosses);
    $('#h-charm-label').classList.toggle('hidden',Boolean(crosses)||method.value==='poke_radar');
    $('#h-rule').textContent=crosses
      ?'Contá un intento por huevo. El progenitor elegido debe tener Defensa 10 y Especial 2 o 10. Si usás Ditto, siempre hereda de Ditto. Con padre portador y 12,5 % de hembras no hay posibilidad de shiny.'
      :method.value==='poke_radar'
      ?'Sumá un encuentro hasta llegar a 40. Después sumá cada uso del radar. La probabilidad inicial supone 4 parches sin bonus de captura.'
      :method.value==='sos'
      ?'Contá solo aliados que aparecen. La probabilidad inicial mejora en los aliados 11, 21 y 31.'+
        (['Sun','Moon'].includes(game.value)?' Después del 255 vuelve al tramo inicial.':'')
      :'En Dynamax Adventures, contá un intento por aventura terminada.';
    $('#h-custom').classList.toggle('hidden',preset);
    $('#h-settings').classList.toggle('hidden',!preset);
    denominator.readOnly=preset;
    const save=profiles.items.find(item=>String(item.id)===profile.value);
    charm.disabled=Boolean(save);
    if(save)charm.checked=Boolean(save.shiny_charm);
    if(crosses){
      const cross=crosses.find(item=>item.key===$('#h-cross').value)||crosses[0];
      denominator.value=Number(cross.denominator.toFixed(2));
    }else denominator.value=preset?Math.round(charm.checked?rule.charm_denominator:rule.denominator):customOdds;
  }
  game.addEventListener('change',()=>{
    methods=catalog.find(item=>item.game===game.value)?.methods||[];
    $('#h-cross').innerHTML=(methods.find(item=>item.crosses)?.crosses||[])
      .map(item=>`<option value="${html(item.key)}">${html(item.name)}</option>`).join('');
    method.innerHTML=methods.map(item=>`<option value="${html(item.key)}">${html(item.name)}</option>`).join('');
    method.disabled=!methods.length;
    profile.innerHTML='<option value="">Sin partida asignada</option>'+profiles.items
      .filter(item=>item.game===game.value)
      .map(item=>`<option value="${item.id}">${html(item.name)}</option>`).join('');
    charm.checked=false;
    updateOdds();
  });
  denominator.addEventListener('input',()=>{customOdds=denominator.value;});
  for(const control of [method,profile,charm,$('#h-cross')])control.addEventListener('change',updateOdds);
  $('#cancel-hunt').addEventListener('click',closeModal);
  $('#hunt-form').addEventListener('submit',async e=>{
    e.preventDefault();
    const data={pokemon:$('#h-name').value,game:game.value,method_key:method.value,save_id:Number(profile.value)||null,
      seconds_per_attempt:Number($('#h-seconds').value)||null};
    if(method.value==='custom'){
      data.method=$('#h-label').value;
      data.probability=1/Number(denominator.value);
    }else{
      if(method.value==='dv_breeding')data.dv_cross=$('#h-cross').value;
      else data.shiny_charm=charm.checked;
    }
    try{
      await request('/api/hunts',{method:'POST',body:JSON.stringify(data)});
      closeModal();toast('Cacería creada');await renderHunts();
    }catch(err){toast(err.message)}
  });
}
function editHuntModal(hunt){
  modal('Editar · '+hunt.pokemon,`<form id="hunt-edit"><div class="form-grid"><div class="field"><label>Intentos · ${html(hunt.name)}</label><input class="control" id="he-count" type="number" min="0" value="${hunt.attempts}" required></div><div class="field"><label>Probabilidad: 1 entre…</label><input id="he-odds" class="control" type="number" min="1" step="any" value="${1/hunt.probability}" required></div><div class="field full"><label>Segundos por intento</label><input id="he-seconds" class="control" type="number" step="any" min="0.01" value="${hunt.seconds_per_attempt||''}" placeholder="Sin especificar"></div></div><div class="form-actions"><button class="btn btn-primary" type="submit">Guardar</button></div></form>`);
  $('#he-count').disabled=hunt.status!=='active';
  if(hunt.sos_chains||hunt.radar_chains||hunt.dv_cross)$('#he-odds').closest('.field').remove();
  $('#hunt-edit').addEventListener('submit',async e=>{e.preventDefault();try{
    const data={save_id:hunt.save_id};
    if(hunt.status==='active')data.attempts=Number($('#he-count').value);
    if(!hunt.sos_chains&&!hunt.radar_chains&&!hunt.dv_cross)data.probability=1/Number($('#he-odds').value);
    if($('#he-seconds').value)data.seconds_per_attempt=Number($('#he-seconds').value);
    await patch('/api/hunts/'+hunt.id,data);closeModal();await renderHunts();}catch(err){toast(err.message)}
  });
}
/** Registrar una phase con especie shiny opcional, separada de la nota. */
function phaseModal(hunt){
  modal('Registrar phase · '+hunt.pokemon,`<p class="description" style="margin-bottom:19px">Anotá el intento en el que apareció un shiny secundario. La especie es opcional y no cambia las probabilidades.</p><form id="phase-form"><div class="form-grid"><div class="field"><label for="phase-number">Intento / aventura</label><input id="phase-number" class="control" type="number" min="0" max="${hunt.attempts}" value="${hunt.attempts}" required></div><div class="field"><label for="phase-species">Pokémon shiny encontrado (opcional)</label><input id="phase-species" class="control" maxlength="100" placeholder="Ej. Golduck"></div><div class="field full"><label for="phase-note">Nota (opcional)</label><input id="phase-note" class="control" maxlength="200" placeholder="Ej. Apareció durante una cadena SOS"></div></div><div class="form-actions"><button class="btn btn-primary" type="submit">Registrar</button></div></form>`);
  $('#phase-form').addEventListener('submit',async e=>{e.preventDefault();try{
    await request(`/api/hunts/${hunt.id}/phases`,{method:'POST',body:JSON.stringify({at_attempt:Number($('#phase-number').value),species:$('#phase-species').value.trim()||null,note:$('#phase-note').value})});
    closeModal();
    toast('Phase registrada');
    await renderHunts();
    const log=document.querySelector(`[data-log="${hunt.id}"]`);
    if(log)log.open=true;
  }catch(err){toast(err.message)}
  });
}
async function renderCompare(){
  app.innerHTML=head('EN DESARROLLO','Comparador de métodos','Elegí una especie y descubrí la manera más rápida de conseguirla según tus juegos y condiciones.')+
    `<div class="panel"><div class="kicker">PRÓXIMO MÓDULO</div><h2>Tiempo estimado de obtención</h2><p class="description">El catálogo y los juegos disponibles ya están en la base. Faltan los datos verificados por juego y método, reglas de OT, Shiny Charm y duración manual de cada intento.</p>
    <div class="notice"><strong>No se muestran rankings inventados.</strong> Se habilitarán cuando los métodos estén identificados y verificados, con fecha y fuente.</div></div>`;
}
function setupAustinImport(){
  const configs=[
    {source:'shiny',input:$('#austin-shiny-file'),button:$('#austin-shiny-preview'),results:$('#austin-shiny-results'),label:'Shiny Dex'},
    {source:'normal',input:$('#austin-normal-file'),button:$('#austin-normal-preview'),results:$('#austin-normal-results'),label:'Living Dex'},
  ];
  async function sendAustin(file,kind,mode,source,digest=''){
    const url='/api/austin/'+kind+'?'+new URLSearchParams({mode,source,...(digest?{digest}:{})});
    const res=await fetch(url,{method:'POST',headers:{'Content-Type':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'},body:file});
    const data=await res.json();
    if(!res.ok)throw Error(typeof data.detail==='string'?data.detail:'Error al importar el Excel');
    return data;
  }
  for(const conf of configs){
    let reviewed=null;
    function reset(){reviewed=null;conf.results.innerHTML='';}
    conf.input.addEventListener('change',reset);
    conf.button.addEventListener('click',async()=>{
      const file=conf.input.files[0],mode='replace';
      if(!file){toast(`Seleccioná el Excel de ${conf.label}`);return;}
      if(!/\.xlsx$/i.test(file.name)){toast('Debe ser un archivo .xlsx');return;}
      reset();conf.button.disabled=true;
      conf.results.textContent='Comparando esta hoja con tu colección…';
      try{
        const data=await sendAustin(file,'preview',mode,conf.source);
        reviewed={file,mode,digest:data.digest};
        const c=data.counts;
        const changes=data.changes.map(x=>`<li>${html(x.name)} · ${html(x.form)}: ${x.source==='NOT'?'Marcar OT ajeno':`${x.before_home} → ${x.after_home} en HOME · ${x.source==='EVO'?'Marcar por evolucionar':'Sin marca EVO'}`}</li>`).join('');
        conf.results.innerHTML=`<div class="austin-summary"><strong>${html(conf.label)} · ${nf.format(c.matched||0)} Pokémon reconocidos</strong>
          <p>${nf.format(c.obtained||0)} con 0 (obtenidos) · ${nf.format(c.pending||0)} con 1 (pendientes) · ${nf.format(c.not_ot||0)} con NOT (OT ajeno)</p>
          ${c.pending_evolution?`<p class="austin-warning">${nf.format(c.pending_evolution)} objetivos por evolucionar (EVO); no suman ejemplares en HOME.</p>`:''}
          <p><strong>${nf.format(c.changed||0)} cambios</strong> · ${nf.format(c.unchanged||0)} sin cambios · ${nf.format(data.warnings_total||0)} advertencias${c.bank_credits_replaced?` · ${nf.format(c.bank_credits_replaced)} aportes Bank absorbidos por el Excel`:''}</p></div>
          ${changes?`<details class="austin-details"><summary>Ver ejemplos de cambios (máximo 30)</summary><ul>${changes}</ul></details>`:''}
          ${data.warnings_total?`<details class="austin-details"><summary>Ver advertencias</summary><ul>${data.warnings.map(x=>`<li>${html(x)}</li>`).join('')}</ul></details>`:''}
          <button class="btn btn-primary" id="austin-${conf.source}-apply" type="button" ${c.changed?'':'disabled'}>Confirmar ${nf.format(c.changed||0)} cambios en ${html(conf.label)}</button>`;
        conf.results.querySelector(`#austin-${conf.source}-apply`)?.addEventListener('click',async()=>{
          if(!reviewed)return;
          const message=`Se aplicarán los estados del Excel de ${conf.label}: 0 = un ejemplar en HOME; 1 y EVO = cero en HOME. Esto puede reducir cantidades anteriores. NOT solo marca OT ajeno. ¿Continuar?`;
          if(!confirm(message))return;
          const button=conf.results.querySelector(`#austin-${conf.source}-apply`);
          button.disabled=true;
          try{
            const saved=await sendAustin(reviewed.file,'apply',reviewed.mode,conf.source,reviewed.digest);
            toast(`${saved.applied} objetivos actualizados`);
            conf.results.innerHTML=`<p class="austin-success">${html(conf.label)}: ${nf.format(saved.applied)} objetivos actualizados. Podés revisar la Pokédex.</p>`;
            reviewed=null;
          }catch(err){toast(err.message);button.disabled=false;}
        });
      }catch(err){conf.results.innerHTML=`<p class="austin-error">${html(err.message)}</p>`;}
      finally{conf.button.disabled=false;}
    });
  }
}
let huntKey='';
try{huntKey=localStorage.getItem('optpoke-hunt-key')||'';}catch{}
function shortcutLabel(){
  if(!huntKey)return 'Espacio / + numérico';
  if(huntKey==='Space')return 'Espacio';
  return huntKey.replace(/^Key|^Digit/,'');
}
function saveShortcut(code){
  huntKey=code;
  try{localStorage.setItem('optpoke-hunt-key',code);}
  catch{toast('El atajo solo se guardó para esta sesión');}
  $('#hunt-key').textContent=shortcutLabel();
}

async function renderSettings(){
  const spriteCache=await request('/api/sprites/cache-status');
  app.innerHTML=head('PREFERENCIAS','Configuración','Elegí tus juegos y guardá una copia portable del progreso.')+
    `<div class="panel"><h2>Juegos y partidas</h2><p class="description">Administrá tus juegos y múltiples partidas, con Shiny Charm independiente. Las nuevas tareas Bank seleccionan una de esas partidas.</p><div class="hunt-actions"><button id="go-games" type="button" class="btn btn-primary">Gestionar mis juegos</button></div></div>
     <div class="panel"><h2>Tecla para sumar un intento</h2>
     <p class="description">En Cacerías, usá «Usar teclado» para elegir entre varias cacerías activas. Cada pulsación suma un intento en la partida seleccionada.</p>
     <div class="hunt-actions"><button type="button" class="btn btn-primary" id="hunt-key" aria-label="Cambiar tecla de cacería">${html(shortcutLabel())}</button>
     <button type="button" class="btn" id="reset-key">Restablecer</button></div></div>
     <div class="panel"><h2>Datos y copias de seguridad</h2><p class="description">El archivo JSON incluye objetivos, tareas Bank, cacerías, phases y configuración. Tu base SQLite vive fuera del código.</p>
     <div class="hunt-actions"><a class="btn" href="/api/backup" download="optpoke-backup.json">↓ Exportar respaldo JSON</a><button id="import-backup" class="btn">↑ Importar respaldo JSON</button><input id="backup-input" type="file" accept=".json,application/json" class="hidden"></div>
     <p class="note">Importar un respaldo sustituye el progreso local actual. Exportá uno primero.</p></div>
     <div class="panel austin-import"><h2>Importar progreso desde AustinJohn</h2>
     <p class="description">Ahora se admiten <strong>dos archivos Excel separados</strong>. Cada uno importa únicamente su colección. La vista previa no escribe nada en la base de datos.</p>
     <div class="austin-source"><h3>Shiny Dex</h3><p class="note">Excel de <strong>Home Shiny Dex Organizer</strong>, hoja <code>S-LivingFormLITE</code>.</p>
       <div class="austin-import-actions"><input id="austin-shiny-file" class="control" type="file" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" aria-label="Seleccionar Excel Shiny de AustinJohn">
       <button id="austin-shiny-preview" class="btn btn-primary" type="button">Revisar Shiny</button></div><div id="austin-shiny-results" role="status" aria-live="polite"></div></div>
     <div class="austin-source"><h3>Living Dex</h3><p class="note">Excel de <strong>Home Living Dex Organizer</strong>, hoja <code>LivingFormLITE</code>.</p>
       <div class="austin-import-actions"><input id="austin-normal-file" class="control" type="file" accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" aria-label="Seleccionar Excel Living de AustinJohn">
       <button id="austin-normal-preview" class="btn btn-primary" type="button">Revisar Living</button></div><div id="austin-normal-results" role="status" aria-live="polite"></div></div>
     <p class="note"><strong>Estados:</strong> 0 = obtenido, 1 = pendiente, <strong>NOT = No OT</strong> (sin asumir captura). <strong>EVO</strong> marca la evolución objetivo como «Por evolucionar» (ej.: Alakazam si tenés Kadabra). El Excel actualiza los estados anteriores: 0 pone un ejemplar en HOME; 1 y EVO ponen cero. Los objetivos ausentes del archivo no cambian. Se ignoran los separadores «Gen». Los archivos originales permanecen intactos.</p>
     </div>
     <div class="panel"><h2>Sprites almacenados localmente</h2>
     <p class="description">Las imágenes se descargan únicamente al mostrarlas por primera vez. Después se sirven desde tu computadora, incluso tras reiniciar la aplicación; no se guardan en SQLite ni en los respaldos JSON.</p>
     <div class="kicker">${spriteCache.images.toLocaleString('es-UY')} imágenes · ${(spriteCache.bytes/1048576).toFixed(1)} MB · ${spriteCache.missing} ausencias recordadas</div>
     <p class="note">${spriteCache.offline?'Modo sin conexión activado: no se hacen solicitudes externas.':'Modo normal: solo se consultan fuentes externas cuando falta una imagen en la caché.'} Para iniciar sin ninguna descarga externa: <code>OPTPOKE_SPRITES_OFFLINE=1 python -m uvicorn app.main:app --reload</code>. Las imágenes que aún no estén guardadas mostrarán un marcador.</p></div>`;
  $('#go-games').addEventListener('click',()=>go('games'));
  const keyButton=$('#hunt-key');
  keyButton.addEventListener('click',()=>{
    keyButton.focus();
    keyButton.textContent='Pulsá una tecla · Escape para cancelar';
    keyButton.onkeydown=event=>{
      if(event.code==='Tab')return;
      event.preventDefault();
      event.stopPropagation();
      if(event.repeat||event.ctrlKey||event.altKey||event.metaKey||event.shiftKey||!event.code)return;
      if(event.code!=='Escape')saveShortcut(event.code);
      keyButton.blur();
    };
  });
  keyButton.addEventListener('blur',()=>{
    keyButton.onkeydown=null;
    keyButton.textContent=shortcutLabel();
  });
  $('#reset-key').addEventListener('click',()=>saveShortcut(''));
  setupAustinImport();
  $('#import-backup').addEventListener('click',()=>$('#backup-input').click());
  $('#backup-input').addEventListener('change',async e=>{
    const file=e.target.files[0];if(!file)return;
    if(!confirm('¿Querés reemplazar el progreso local con este respaldo? Esta acción no se puede deshacer.'))return;
    try{const data=JSON.parse(await file.text());await request('/api/backup',{method:'POST',body:JSON.stringify(data)});toast('Respaldo importado');await renderSettings();}
    catch(err){toast(err.message)}
  });
}
// Counter keyboard shortcut when a hunt is visible and the user is not typing.
document.addEventListener('keydown',e=>{
  if(state.page!=='hunts'||!$('#modal-layer').classList.contains('hidden'))return;
  if(e.defaultPrevented||e.isComposing||e.ctrlKey||e.altKey||e.metaKey||e.shiftKey)return;
  if(huntKey?e.code!==huntKey:!['Space','NumpadAdd'].includes(e.code))return;
  if(document.activeElement?.matches('input,textarea,select,[contenteditable]'))return;
  if(['Space','Enter','NumpadEnter'].includes(e.code)&&document.activeElement?.matches('button,summary,a'))return;
  const card=document.querySelector('.hunt-card:not(.is-folded) [data-key-target][aria-pressed="true"]')?.closest('.hunt-card');
  if(!card)return;
  e.preventDefault();
  if(!e.repeat)card.querySelector('[data-delta="1"]').click();
});
go('shiny');

request('/api/runtime').then(config => {
  if (config.demo) {
    const notice = document.createElement('div');
    notice.textContent = 'DEMO · Datos ficticios · Los cambios se descartan al cerrar';
    notice.setAttribute('role', 'status');
    notice.style.cssText = 'padding:12px;background:#d6f282;color:#17251d;text-align:center;font-weight:bold';
    document.querySelector('.main-area').prepend(notice);
    document.title = 'DEMO · Opt. Poke';
  }
}).catch(() => {});

