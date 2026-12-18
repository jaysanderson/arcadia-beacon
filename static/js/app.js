import { $, $$, api, icon, esc } from './lib.js';
import { openReveal } from './pages/reveal.js';
import { openEvidence, closeEvidence } from './evidence.js';
import { labelsReady } from './labels.js';

const ROUTES = [
  { path: '', name: 'Action board', icon: 'home', group: 'Insight', mod: () => import('./pages/home.js') },
  { path: 'threads', name: 'Threads', icon: 'thread', group: 'Insight', mod: () => import('./pages/threads.js') },
  { path: 'analytics', name: 'Analytics', icon: 'chart', group: 'Insight', mod: () => import('./pages/analytics.js') },
  { path: 'questions', name: 'Questions', icon: 'ask', group: 'Investigate', mod: () => import('./pages/ask.js') },
  { path: 'journeys', name: 'Journeys', icon: 'graph', group: 'Investigate', mod: () => import('./pages/journeys.js') },
  { path: 'visibility', name: 'LLM visibility', icon: 'eye', group: 'Investigate', mod: () => import('./pages/visibility.js') },
  { path: 'gap', name: 'Message gap', icon: 'gap', group: 'Investigate', mod: () => import('./pages/gap.js') },
  { path: 'signals', name: 'Signals', icon: 'signal', group: 'Investigate', mod: () => import('./pages/signals.js') },
  { path: 'chat', name: 'Chat agent', icon: 'agent', group: 'Automate', mod: () => import('./pages/chat.js') },
  { path: 'studio', name: 'QBR studio', icon: 'pen', group: 'Automate', mod: () => import('./pages/studio.js') },
  { path: 'governance', name: 'Governance', icon: 'shield', group: 'Admin', mod: () => import('./pages/governance.js') },
];

let cleanup = null;
let lastHash = '#/';
let seq = 0;

function buildNav() {
  let html = '', last = '';
  for (const r of ROUTES) {
    if (r.group !== last) { html += `<div class="nav-group">${r.group}</div>`; last = r.group; }
    html += `<a class="nav-item" href="#/${r.path}" data-path="${r.path}">${icon(r.icon)}<span>${r.name}</span></a>`;
  }
  $('#nav').innerHTML = html;
}

function parse() {
  const h = location.hash.replace(/^#\/?/, '');
  const [p, qs] = h.split('?');
  let [first, ...rest] = p.split('/');
  if (first === 'qbr') first = 'studio';
  return { first, rest, q: new URLSearchParams(qs || '') };
}

function closeRail() { $('#rail').classList.remove('open'); $('#scrim').classList.remove('on'); $('#burger').setAttribute('aria-expanded', 'false'); }

async function route() {
  const my = ++seq;
  const { first, rest, q } = parse();
  if (first === 'doc') {
    history.replaceState(null, '', lastHash);
    await labelsReady();
    const fn = decodeURIComponent(rest.join('/'));
    openEvidence({ kind: 'doc', filename: fn, label: fn }, '');
    return;
  }
  lastHash = location.hash || '#/';
  const r = ROUTES.find((x) => x.path === first);
  const main = $('#main');
  if (typeof cleanup === 'function') { try { cleanup(); } catch {} cleanup = null; }
  closeRail();
  if (!r) { location.replace('#/'); return; }
  $$('.nav-item').forEach((a) => a.classList.toggle('active', a.dataset.path === r.path));
  $('#crumbs').innerHTML = `Beacon <span class="faint">/</span> <b>${esc(r.name)}</b>`;
  document.title = `${r.name} - Beacon`;
  main.innerHTML = '<div class="skel" style="height:140px;margin-bottom:16px"></div><div class="skel" style="height:320px"></div>';
  try {
    const mod = await r.mod();
    if (my !== seq) return;
    main.innerHTML = '';
    cleanup = (await mod.render(main, { rest, q, navigate })) || null;
  } catch (e) {
    if (my !== seq) return;
    main.innerHTML = `<div class="state err" role="alert"><h3>This page failed to load</h3><div>${esc(e.message || e)}</div><button class="btn sm" onclick="location.reload()">Reload</button></div>`;
  }
  setTimeout(cueTables, 1500); setTimeout(cueTables, 5000);
  main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}
function cueTables() { if (!matchMedia('(max-width:820px)').matches) return; $$('.tablewrap').forEach((w) => { if (w.scrollWidth > w.clientWidth + 4) w.dataset.cue = '1'; }); }
export const navigate = (h) => { location.hash = h; };

async function heartbeat() {
  const chip = $('#livechip');
  try {
    const h = await api('/api/health', { timeout: 20000 });
    chip.className = 'livechip ok';
    chip.querySelector('span').textContent = `Live - ${h.documents} documents`;
  } catch (e) {
    chip.className = 'livechip bad';
    chip.querySelector('span').textContent = 'Platform unreachable';
  }
}

function init() {
  buildNav();
  $('#how-btn').addEventListener('click', openReveal);
  $('#burger').addEventListener('click', () => { const o = !$('#rail').classList.contains('open'); $('#rail').classList.toggle('open', o); $('#scrim').classList.toggle('on', o); $('#burger').setAttribute('aria-expanded', String(o)); });
  $('#scrim').addEventListener('click', closeRail);
  $('#rail-close').addEventListener('click', closeRail);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeRail(); });
  $('#quick').addEventListener('submit', (e) => {
    e.preventDefault();
    const v = $('#quick-q').value.trim();
    if (v) { navigate(`#/questions?q=${encodeURIComponent(v)}`); $('#quick-q').blur(); }
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName)) { e.preventDefault(); $('#quick-q').focus(); }
  });
  window.addEventListener('hashchange', () => { closeEvidence(); route(); });
  route();
  heartbeat();
}
init();
