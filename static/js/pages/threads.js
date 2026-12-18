import { $, $$, api, esc, failure, loading, trunc } from '../lib.js';
import { labelsReady } from '../labels.js';
import { openEvidence } from '../evidence.js';

const ENG = { 'knowledge graph': 'graph', SQL: 'sql', gap: 'gap' };
const KIND_LBL = { entity: 'Thread', doc: 'Document', opp: 'Opportunity', metric: 'SQL rollup', gap: 'Gap' };

function nodeHtml(n, from) {
  const lbl = n.label;
  const clickable = !!n.ev && !n.gap;
  const val = n.kind === 'opp' ? `<div class="tn-val">${esc(n.sub.split(' - ')[1] || '')}</div><div class="tn-sub">${esc(n.sub.split(' - ')[0])}</div>` : (n.sub ? `<div class="tn-sub">${esc(trunc(n.sub, 150))}</div>` : '');
  const via = from.length ? `<div class="tn-via">Connected from ${esc(from.join(', '))}</div>` : '';
  return `<${clickable ? 'button' : 'div'} class="tn k-${n.kind}${n.gap ? ' gapn' : ''}" data-id="${esc(n.id)}" ${clickable ? 'type="button"' : ''}>
    <div class="tn-k">${esc(KIND_LBL[n.kind] || n.kind)}${clickable && n.kind !== 'entity' ? '<i aria-hidden="true">&rarr;</i>' : ''}</div>
    <div class="tn-t">${esc(trunc(lbl, 90))}</div>${val}${via}</${clickable ? 'button' : 'div'}>`;
}

function canvasHtml(d) {
  const used = d.columns.filter((c) => d.nodes.some((n) => n.col === c.id));
  const byId = Object.fromEntries(d.nodes.map((n) => [n.id, n]));
  const from = {}; d.edges.forEach((e) => { (from[e.to] = from[e.to] || []).push(trunc(byId[e.from]?.label || '', 40)); });
  return `<div class="tcanvas" id="tc"><svg class="tedges" id="te" aria-hidden="true"></svg><div class="tcols" style="--n:${used.length}">${used.map((c) => `<div class="tcol"><div class="tcol-h">${esc(c.title)}</div>${d.nodes.filter((n) => n.col === c.id).map((n) => nodeHtml(n, [...new Set(from[n.id] || [])])).join('')}</div>`).join('')}</div></div>`;
}

function drawEdges(d) {
  const tc = $('#tc'), svg = $('#te'); if (!tc || !svg) return;
  if (matchMedia('(max-width:820px)').matches) { svg.innerHTML = ''; return; }
  const box = tc.getBoundingClientRect();
  svg.setAttribute('width', box.width); svg.setAttribute('height', box.height); svg.setAttribute('viewBox', `0 0 ${box.width} ${box.height}`);
  const pos = {};
  $$('.tn', tc).forEach((el) => { const r = el.getBoundingClientRect(); pos[el.dataset.id] = { l: r.left - box.left, r: r.right - box.left, y: r.top - box.top + r.height / 2 }; });
  svg.innerHTML = d.edges.map((e) => {
    const a = pos[e.from], b = pos[e.to]; if (!a || !b) return '';
    const x1 = a.r, x2 = b.l, dx = Math.max(30, (x2 - x1) / 2);
    return `<path class="te ${ENG[e.engine] || 'graph'}" data-a="${esc(e.from)}" data-b="${esc(e.to)}" d="M${x1},${a.y} C${x1 + dx},${a.y} ${x2 - dx},${b.y} ${x2},${b.y}"/>`;
  }).join('');
}

function wireHover(d) {
  const tc = $('#tc'); if (!tc) return;
  const on = (id) => {
    const keep = new Set([id]);
    d.edges.forEach((e) => { if (e.from === id) keep.add(e.to); if (e.to === id) keep.add(e.from); });
    tc.classList.toggle('has-sel', !!id);
    $$('.tn', tc).forEach((el) => el.classList.toggle('on', keep.has(el.dataset.id)));
    $$('.te', tc).forEach((el) => el.classList.toggle('on', !!id && (el.dataset.a === id || el.dataset.b === id)));
  };
  $$('.tn', tc).forEach((el) => {
    el.addEventListener('mouseenter', () => on(el.dataset.id)); el.addEventListener('mouseleave', () => on(null));
    el.addEventListener('focus', () => on(el.dataset.id)); el.addEventListener('blur', () => on(null));
    if (el.tagName === 'BUTTON') el.addEventListener('click', () => { const n = d.nodes.find((x) => x.id === el.dataset.id); if (n?.ev) openEvidence(n.ev, n.ev.text || ''); });
  });
}

function footHtml(d) {
  const r = d.rollup;
  const line = r.segments.length ? r.segments.map((s) => `<span>${esc(s)}</span>`).join('<i class="dotsep"></i>') : '<span>No connected records were returned for this thread.</span>';
  const act = d.action
    ? `<div class="tact"><div class="lbl2">Recommended action, from the insight agent</div><p>${esc(d.action.action || '')}</p><div class="xs muted">From the board card: ${esc(trunc(d.action.finding || '', 160))}</div></div>`
    : `<div class="tact none"><div class="lbl2">Recommended action</div><p class="muted">No insight-agent card on the Action board names this thread yet, so no action is shown. Beacon does not write one by hand.</p></div>`;
  return `<div class="tfoot"><div class="lbl2">The line to take into the room</div><div class="tline">${line}</div>${act}</div>`;
}

function hopsHtml(d) {
  return `<details class="thops"><summary>How this thread was built: ${d.hops.length} queries, ${(d.computed_ms / 1000).toFixed(1)} s, no model calls</summary><div class="thops-b">${d.hops.map((h) => `<div class="hop">
    <div class="row"><span class="chip ${h.engine === 'SQL' ? 'blue' : 'brass'}">${esc(h.engine)}</span><b>${esc(h.label)}</b><span class="xs muted">${h.error ? 'failed' : h.rows + ' row' + (h.rows === 1 ? '' : 's')}</span></div>
    ${h.error ? `<div class="xs" style="color:var(--red);margin-top:4px">This hop failed (${esc(h.error)}). It is not drawn.</div>` : h.rows === 0 ? `<div class="xs muted" style="margin-top:4px">${esc(h.empty_meaning)}</div>` : ''}
    <pre>${esc(h.query)}</pre></div>`).join('')}</div></details>`;
}

export async function render(root, { q }) {
  await labelsReady();
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Insight</div><h1>Threads</h1>
    <p>Follow one thing through every silo. Pick an objection, a competitor, a request or a campaign and see the calls, accounts, pipeline, content and AI answers it connects, joined through the facts the platform extracted into its knowledge graph.</p></div>
    <span class="chip live blue" title="No model is called when a thread is built">Computed live - no model calls</span></div>
    <div id="starters" class="starters">${loading(1, 120)}</div>
    <div class="row" style="margin:14px 0 18px"><label class="lbl" for="pick" style="margin:0">Or pick any entity</label><select id="pick" style="width:auto;min-width:260px"><option value="">Choose...</option></select></div>
    <div id="thread"></div>`;
  let ent;
  try { ent = await api('/api/threads/entities', { timeout: 60000 }); }
  catch (e) { $('#starters').innerHTML = failure(e); $('#retry')?.addEventListener('click', () => location.reload()); return; }
  $('#starters').innerHTML = ent.starters.map((s) => `<button class="starter" data-k="${esc(s.key)}"><span class="chip">${esc(s.type)}</span><b>${esc(s.title)}</b><span class="small muted">${esc(s.blurb)}</span></button>`).join('');
  $('#pick').insertAdjacentHTML('beforeend', ent.groups.map((g) => `<optgroup label="${esc(g.label)}">${g.items.map((i) => `<option value="${esc(i.key)}">${esc(i.label)}</option>`).join('')}</optgroup>`).join(''));

  let cur = null, redraw = null, tok = 0;
  const onResize = () => { clearTimeout(redraw); redraw = setTimeout(() => cur && drawEdges(cur), 120); };
  window.addEventListener('resize', onResize);

  async function show(key) {
    const my = ++tok;
    $$('.starter').forEach((b) => b.classList.toggle('on', b.dataset.k === key));
    $('#pick').value = [...$('#pick').options].some((o) => o.value === key) ? key : '';
    history.replaceState(null, '', `#/threads?e=${encodeURIComponent(key)}`);
    $('#thread').innerHTML = `<div class="card"><div class="card-b">${loading(3, 80)}</div></div>`;
    try {
      const d = await api(`/api/thread?key=${encodeURIComponent(key)}`, { timeout: 60000 });
      if (my !== tok) return;
      cur = d;
      $('#thread').innerHTML = `<div class="card tcard"><div class="card-h"><div><h2>${esc(d.label)}</h2><div class="sub">${esc(d.sub)} thread. Select any node to read its evidence.</div></div>
        <div class="tlegend"><span><i class="lg graph"></i>Knowledge graph</span><span><i class="lg sql"></i>SQL</span><span><i class="lg gap"></i>Gap</span></div></div>
        <div class="card-b">${canvasHtml(d)}${footHtml(d)}${hopsHtml(d)}</div></div>`;
      requestAnimationFrame(() => { drawEdges(d); wireHover(d); });
    } catch (e) { if (my === tok) { $('#thread').innerHTML = failure(e); $('#retry')?.addEventListener('click', () => show(key)); } }
  }
  $('#starters').addEventListener('click', (e) => { const b = e.target.closest('.starter'); if (b) show(b.dataset.k); });
  $('#pick').addEventListener('change', (e) => { if (e.target.value) show(e.target.value); });
  show(q.get('e') || ent.starters[0].key);
  return () => { window.removeEventListener('resize', onResize); clearTimeout(redraw); };
}
