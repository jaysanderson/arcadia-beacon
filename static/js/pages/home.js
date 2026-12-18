import { $, $$, api, esc, failure, loading, trunc } from '../lib.js';
import { money, moneyShort, human, KIND_ICON } from '../data.js';
import { labelsReady, clean } from '../labels.js';
import { wireEvidence } from '../evidence.js';
import { pollRun } from '../agentpanel.js';

const SK = 'beacon.board.status.v1';
const statuses = () => { try { return JSON.parse(localStorage.getItem(SK) || '{}'); } catch { return {}; } };
const setStatus = (k, v) => { const s = statuses(); s[k] = v; try { localStorage.setItem(SK, JSON.stringify(s)); } catch {} };
const hash = (t) => { let h = 5381; for (const c of String(t)) h = ((h << 5) + h + c.charCodeAt(0)) >>> 0; return h.toString(36); };

const GO = [
  [/visib|LLM|assistant|citation|cited/i, '#/visibility', 'LLM visibility'],
  [/objection|message|content|pricing page|battle card|rebuttal/i, '#/gap', 'Message gap'],
  [/campaign|pipeline|spend|event|webinar/i, '#/analytics', 'Analytics'],
  [/account|stalled|deal|opportunit/i, '#/journeys', 'Journeys'],
  [/corvexa|competitor|launch|price change/i, '#/signals', 'Signals'],
];
const goLinks = (c) => { const t = `${c.finding} ${c.recommended_action} ${c.value_rationale}`; return GO.filter(([re]) => re.test(t)).slice(0, 3); };

const CONF = { high: ['green', 'High confidence'], medium: ['blue', 'Medium confidence'], low: ['amber', 'Low confidence'] };

export async function render(root) {
  await labelsReady();
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Insight</div><h1>Action board</h1>
    <p>Where value can be created now. Each card is a finding the platform's insight agent produced from your calls, content, campaigns and analytics, with the evidence behind it and the action it recommends.</p></div>
    <div class="row"><span class="chip brass live" id="runchip">Reading the latest run</span><button class="btn primary" id="runbtn">Run the insight agent now</button></div></div>
    <div id="runstate"></div>
    <div id="stages" class="kpis" style="margin-bottom:18px;grid-template-columns:repeat(auto-fit,minmax(180px,1fr))"></div>
    <div class="seg" id="flt" style="margin-bottom:16px"><button class="on" data-f="all">All</button><button data-f="new">New</button><button data-f="accepted">Accepted</button><button data-f="done">Done</button></div>
    <div id="board">${loading(3, 220)}</div>
    <div class="marker neutral" style="margin-top:20px"><div><b>How to read this board.</b> The cards are exactly the records the insight agent returned on its last run, ranked by the dollar value it cites and its stated confidence. Nothing is written by hand. If a run returns fewer findings, the board shows fewer. Accepted and Done are stored in this browser only; nothing is written back to a CRM or marketing tool.</div></div>`;
  let data = null, filter = 'all', stopPoll = null, alive = true;
  const byKey = {};

  const stageTiles = async () => {
    try {
      const p = await api('/api/pipeline', { timeout: 60000 });
      $('#stages').innerHTML = Object.entries(p.by_stage).map(([s, v]) => `<div class="kpi"><div class="v" style="font-size:28px">${esc(moneyShort(v.value))}</div><div class="l">${esc(human(s))} - ${v.n} opportunit${v.n === 1 ? 'y' : 'ies'}</div></div>`).join('');
    } catch (e) { $('#stages').innerHTML = ''; }
  };

  const card = (c, i) => {
    byKey[c.key] = c;
    const st = statuses()[hash(c.finding)] || 'new';
    const [cc, cl] = CONF[c.confidence] || ['', c.confidence ? `${esc(c.confidence)} confidence` : 'Confidence not stated'];
    const links = goLinks(c);
    return `<article class="insight ${st}" data-k="${c.key}" id="ins-${i}">
      <div class="ins-rank">${i + 1}</div>
      <div class="ins-main">
        <div class="row" style="justify-content:space-between;margin-bottom:8px"><div class="row" style="gap:8px"><span class="chip ${cc}">${cl}</span>${c.value_aud ? `<span class="chip brass">${esc(moneyShort(c.value_aud))} cited</span>` : ''}</div>
          <div class="seg sm" data-k="${c.key}" role="group" aria-label="Status"><button data-s="new" class="${st === 'new' ? 'on' : ''}">New</button><button data-s="accepted" class="${st === 'accepted' ? 'on' : ''}">Accepted</button><button data-s="done" class="${st === 'done' ? 'on' : ''}">Done</button></div></div>
        <h3 class="ins-find">${esc(clean(c.finding))}</h3>
        <div class="ins-grid">
          <div class="ins-act"><div class="xs muted lbl2">Recommended action</div><p>${esc(clean(c.recommended_action || 'The agent did not state an action for this finding.'))}</p></div>
          <div><div class="xs muted lbl2">Why it is worth doing</div><p>${esc(clean(c.value_rationale || 'No value rationale was returned.'))}</p></div>
        </div>
        <div class="xs muted lbl2" style="margin-top:12px">Evidence (select to read it)</div>
        <div class="evs">${(c.evidence || []).map((e, j) => e.kind === 'note' ? `<span class="evnote">${esc(trunc(e.label, 120))}</span>` : `<button class="evchip ${e.kind}" data-ev="${c.key}:${j}" title="${esc(e.kind === 'doc' ? 'Open the source' : 'Open the rows')}">${e.kind === 'doc' ? (KIND_ICON[e.dockind] || '&#9776;') + ' ' : e.kind === 'table' ? '&#9638; ' : ''}${esc(trunc(e.label, 56))}</button>`).join('') || '<span class="small muted">The agent returned no evidence references for this finding.</span>'}</div>
        ${links.length ? `<div class="row" style="margin-top:12px;gap:14px"><span class="xs muted">Go deeper</span>${links.map(([, h, n]) => `<a class="small" href="${h}">${n} &rarr;</a>`).join('')}</div>` : ''}
      </div></article>`;
  };

  const draw = () => {
    if (!data) return;
    const st = statuses();
    const list = data.insights.filter((c) => filter === 'all' || (st[hash(c.finding)] || 'new') === filter);
    const counts = { all: data.insights.length };
    for (const c of data.insights) { const k = st[hash(c.finding)] || 'new'; counts[k] = (counts[k] || 0) + 1; }
    $$('#flt button').forEach((b) => { b.textContent = `${b.dataset.f[0].toUpperCase()}${b.dataset.f.slice(1)} ${counts[b.dataset.f] || 0}`; b.classList.toggle('on', b.dataset.f === filter); });
    if (!data.insights.length) {
      $('#board').innerHTML = `<div class="state"><h3>${data.state === 'no-agent' ? 'The insight agent was not found on the platform' : 'No insight run to show yet'}</h3><div>${data.state === 'no-agent' ? 'Check the project setup.' : 'Run the insight agent. It reads the campaign, pipeline, call, content and visibility data and returns findings, which appear here. It takes one to two minutes.'}</div></div>`;
      return;
    }
    $('#board').innerHTML = `<div class="stack" style="gap:16px">${list.map((c) => card(c, data.insights.indexOf(c))).join('') || '<div class="state"><h3>Nothing in this view</h3></div>'}</div>`;
  };

  const load = async () => {
    try {
      data = await api('/api/board', { timeout: 90000 });
      const r = data.run;
      $('#runchip').textContent = r ? `Last run ${new Date((r.finished || r.started) + (String(r.finished || r.started).endsWith('Z') ? '' : 'Z')).toLocaleString('en-AU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'UTC' })} UTC - about US$${(r.usage?.estimated_usd ?? 0).toFixed(4)}` : 'No run yet';
      draw();
    } catch (e) { $('#board').innerHTML = failure(e); $('#runchip').textContent = 'Failed'; $('#retry')?.addEventListener('click', () => { $('#board').innerHTML = loading(3, 220); load(); }); }
  };

  $('#runbtn').addEventListener('click', async () => {
    const btn = $('#runbtn'); btn.disabled = true;
    const rs = $('#runstate');
    rs.innerHTML = '<div class="state"><span class="spin"></span><div>Starting the insight agent on the platform</div></div>';
    try {
      const aid = data?.agent_id || (await api('/api/agents', { timeout: 40000 })).agents.find((a) => a.fixed_prompt)?.id;
      const r = await api(`/api/agents/${aid}/fire`, { method: 'POST', body: {}, timeout: 40000 });
      stopPoll = pollRun(aid, r.run_id, (u) => {
        if (!alive) return;
        if (u.error) { rs.innerHTML = `<div class="state err" role="alert"><h3>Could not read the run</h3><div>${esc(u.error.message)}</div></div>`; btn.disabled = false; return; }
        if (u.live) {
          rs.innerHTML = `<div class="state"><span class="spin"></span><div><b>The insight agent is running</b> - ${u.secs} s elapsed (model ${esc(r.model)})</div>${u.secs > 60 ? '<div class="small muted">Slower than usual. The platform keeps working and the cost is shown on the board when it finishes.</div>' : '<div class="small muted">It runs four SQL queries over the data, then writes its findings. One to two minutes is normal.</div>'}${u.capped ? '<div class="small">This page has stopped checking. Reload in a moment; the run is not lost.</div>' : ''}</div>`;
        } else {
          btn.disabled = false;
          if (u.run.status === 'succeeded') { rs.innerHTML = ''; load(); }
          else rs.innerHTML = `<div class="state err" role="alert"><h3>The run ended as ${esc(u.run.status)}</h3><div>${esc(JSON.stringify(u.run.error || 'No error detail returned').slice(0, 260))} A run stopped by the platform's output limit is safe to run once more.</div></div>`;
        }
      });
    } catch (e) { rs.innerHTML = `<div class="state err" role="alert"><h3>${e.status === 429 ? 'Demo budget guard' : 'Could not start the run'}</h3><div>${esc(e.message)}</div></div>`; btn.disabled = false; }
  });

  $('#flt').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { filter = b.dataset.f; draw(); } });
  $('#board').addEventListener('click', (e) => {
    const b = e.target.closest('.seg.sm button'); if (!b) return;
    const k = b.closest('.seg').dataset.k; const c = byKey[k]; if (!c) return;
    setStatus(hash(c.finding), b.dataset.s); draw();
  });
  wireEvidence($('#board'), (id) => { const [k, j] = id.split(':'); const e = byKey[k]?.evidence?.[+j]; return e ? { ...e, q: byKey[k].finding } : null; });
  stageTiles(); await load();
  return () => { alive = false; if (stopPoll) stopPoll(); };
}
