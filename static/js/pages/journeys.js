import { $, $$, api, esc, failure, loading } from '../lib.js';
import { fmtDay, moneyShort, human } from '../data.js';
import { labelsReady } from '../labels.js';
import { openEvidence } from '../evidence.js';

const KIND = { campaign: ['Campaign touch', 'amber'], call: ['Call', 'blue'], event: ['Event', 'brass'], opp: ['Pipeline', 'green'] };
const STAGE_CLS = (s) => (/won/i.test(s) ? 'green' : /lost/i.test(s) ? 'red' : /stall/i.test(s) ? 'amber' : '');

export async function render(root, { q }) {
  await labelsReady();
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Investigate</div><h1>Account journeys</h1>
    <p>One account's path through campaigns, calls and the pipeline, assembled from the opportunities table, the campaign table and the facts the platform extracted from each call. Select any step to read the evidence.</p></div></div>
    <div class="grid g-main-l"><div class="card" style="align-self:start"><div class="card-h"><h3>Accounts</h3></div><div class="card-b" style="padding-top:6px" id="accts">${loading(4, 46)}</div></div>
    <div class="stack"><div class="card"><div class="card-h"><div><h2 id="jt">Journey</h2><div class="sub" id="js"></div></div></div><div class="card-b" id="tl">${loading(3, 70)}</div></div>
    <div class="card"><div class="card-h"><div><h3>The same account in the knowledge graph</h3><div class="sub">A live SPARQL query over the facts stored as triples</div></div></div><div class="card-b" id="gq"></div></div></div></div>`;
  let accounts = [], cur = null, ev = {};
  try { accounts = await api('/api/journey/accounts', { timeout: 60000 }); }
  catch (e) { $('#accts').innerHTML = failure(e); $('#tl').innerHTML = ''; $('#retry')?.addEventListener('click', () => location.reload()); return; }
  if (!accounts.length) { $('#accts').innerHTML = '<div class="small muted">No accounts in the opportunities table.</div>'; return; }
  $('#accts').innerHTML = accounts.map((a) => `<button class="acct" data-a="${esc(a.account)}"><b>${esc(a.account)}</b><span class="chip ${STAGE_CLS(a.stage)}">${esc(human(a.stage))}</span><small>${esc(moneyShort(a.value_aud))}</small></button>`).join('');

  async function show(name) {
    cur = name;
    $$('.acct').forEach((b) => b.classList.toggle('on', b.dataset.a === name));
    $('#jt').textContent = name; $('#js').textContent = 'Reading the journey'; $('#tl').innerHTML = loading(3, 70); $('#gq').innerHTML = '';
    try {
      const j = await api(`/api/journey?account=${encodeURIComponent(name)}`, { timeout: 60000 });
      if (cur !== name) return;
      ev = {};
      $('#js').textContent = `${j.events.length} steps across campaigns, calls and the pipeline`;
      $('#tl').innerHTML = j.events.length ? `<ol class="timeline">${j.events.map((e, i) => {
        ev[i] = e.ref.doc ? { kind: 'doc', filename: e.ref.doc, label: e.title, q: e.detail } : { kind: 'table', table: e.ref.table, text: e.ref.ref, label: e.title };
        const [lab, cls] = KIND[e.kind] || ['Step', ''];
        return `<li class="tl-item ${e.kind}"><div class="tl-dot"></div><div class="tl-body"><div class="row" style="gap:8px"><time>${esc(fmtDay(e.date))}</time><span class="chip ${cls}">${lab}</span></div><button class="tl-title" data-ev="${i}">${esc(e.title)}</button>${e.detail ? `<div class="small muted">${esc(e.detail)}</div>` : ''}</div></li>`;
      }).join('')}</ol>` : '<div class="state"><h3>No dated steps for this account</h3></div>';
      $('#gq').innerHTML = `<details><summary class="small muted" style="cursor:pointer">Show the SPARQL</summary><pre class="mono" style="white-space:pre-wrap;background:#f2f4f7;padding:12px;border-radius:8px;margin:10px 0">${esc(j.sparql)}</pre></details>
        ${j.graph.length && !j.graph[0].error ? `<table class="t"><thead><tr><th>Document</th><th>Objection</th><th>Competitor</th></tr></thead><tbody>${j.graph.map((g) => `<tr><td class="small">${esc(g.document)}</td><td class="small">${esc(g.objection || '-')}</td><td class="small">${esc(g.competitor || '-')}</td></tr>`).join('')}</tbody></table>` : `<div class="small muted">${j.graph[0]?.error ? 'The graph query did not return (status ' + esc(j.graph[0].error) + ').' : 'No documents are linked to this account in the graph.'}</div>`}`;
    } catch (e) { $('#tl').innerHTML = failure(e); $('#retry')?.addEventListener('click', () => show(name)); }
  }
  $('#accts').addEventListener('click', (e) => { const b = e.target.closest('.acct'); if (b) show(b.dataset.a); });
  $('#tl').addEventListener('click', (e) => { const b = e.target.closest('[data-ev]'); if (b && ev[b.dataset.ev]) openEvidence(ev[b.dataset.ev], ev[b.dataset.ev].q || ''); });
  const want = q.get('account');
  const first = accounts.find((a) => a.account === want) || accounts.find((a) => /drayfield/i.test(a.account)) || accounts[0];
  await show(first.account);
}
