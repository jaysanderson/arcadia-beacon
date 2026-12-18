import { $, api, esc, failure, loading, fmtTime } from '../lib.js';
import { labelsReady } from '../labels.js';
import { renderRun, pollRun } from '../agentpanel.js';

const STARTERS = [
  'How many pricing objections did we hear in demos, and which accounts raised them?',
  'Which campaign returned the most pipeline for each dollar of spend?',
  'Which accounts mention Corvexa, and what stage is each opportunity at?',
  'In which question categories do AI assistants cite Corvexa but not Arcadia?',
];

export async function render(root) {
  await labelsReady();
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Automate</div><h1>Chat agent</h1>
    <p>A conversation agent defined on the platform. It decides which tool to use, runs real SQL or searches the documents, and answers from the result. The trace on the right is the receipt for every answer.</p></div></div>
    <div class="grid g-main"><div class="stack"><div class="card"><div class="card-b" id="box">${loading(2, 60)}</div></div>
      <div class="marker"><div><b>Honest marker.</b> This agent writes its own SQL on the cheapest model tier. It is reliable on the question shapes its prompt covers and can still get a query wrong outside them, so check the trace, which shows the exact SQL it ran. For figures you will put in front of someone, use the Analytics and Message gap pages, which run fixed, stored queries. Each run is independent: multi-turn chat is a studio feature today.</div></div></div>
    <div class="card" style="align-self:start"><div class="card-h"><div><h3>Run trace</h3><div class="sub" id="rsub">Ask a question to see the steps</div></div></div><div class="card-b" id="trace"><div class="small muted">Every tool call the agent makes appears here, with its arguments and the cost of the run.</div></div></div></div>`;
  let alive = true, stop = null, agent = null;
  try {
    const d = await api('/api/agents', { timeout: 40000 });
    agent = d.agents.find((a) => !a.fixed_prompt);
  } catch (e) { $('#box').innerHTML = failure(e); $('#retry')?.addEventListener('click', () => location.reload()); return; }
  if (!agent) { $('#box').innerHTML = '<div class="state"><h3>The chat agent is not on the platform yet</h3></div>'; return; }
  $('#box').innerHTML = `<div class="row" style="gap:6px;margin-bottom:10px"><span class="chip blue">Conversation agent</span><span class="chip">${esc(agent.model_id || '')}</span><span class="chip">Tools: ${esc((agent.tools || []).join(', '))}</span></div>
    <label class="lbl" for="t">Ask the agent</label><textarea id="t" maxlength="400" placeholder="For example: which campaign returned the most pipeline for each dollar of spend?"></textarea>
    <div class="row" style="margin-top:8px"><button class="btn primary" id="go">Run</button><span class="xs muted">One agent run: a model call, one or two SQL tool calls, a second model call. A few tenths of a US cent, one to two minutes.</span></div>
    <div class="xs muted lbl2" style="margin-top:14px">Try one of these</div><div class="suggest" style="grid-template-columns:1fr">${STARTERS.map((s) => `<button data-q="${esc(s)}">${esc(s)}</button>`).join('')}</div>`;
  const show = (runId) => {
    if (stop) stop();
    $('#trace').innerHTML = loading(3, 36);
    stop = pollRun(agent.id, runId, (u) => {
      if (!alive) return;
      if (u.error) { $('#trace').innerHTML = failure(u.error); $('#retry')?.addEventListener('click', () => show(runId)); return; }
      $('#trace').innerHTML = renderRun(u.run) + (u.live && u.secs > 60 ? `<div class="state" style="margin-top:12px"><h3>Still running after ${u.secs} seconds</h3><div>Slower than usual. The platform keeps working and the cost shows here when it finishes.</div></div>` : '') + (u.capped ? '<div class="state err"><h3>This page has stopped checking</h3><div>The platform has not reported a result yet. Ask again in a moment; nothing is lost.</div></div>' : '');
      $('#rsub').textContent = u.live ? `Running on the platform - ${u.secs} s elapsed` : `Finished ${fmtTime(u.run.finished)}`;
      if (!u.live) $('#go').disabled = false;
    });
  };
  const run = async () => {
    const t = $('#t').value.trim(); if (!t) return;
    $('#go').disabled = true;
    try { const r = await api(`/api/agents/${agent.id}/fire`, { method: 'POST', body: { prompt: t }, timeout: 40000 }); $('#rsub').textContent = `Queued on the platform (model ${r.model})`; show(r.run_id); }
    catch (e) { $('#trace').innerHTML = `<div class="state err" role="alert"><h3>${e.status === 429 ? 'Demo budget guard' : 'Could not start the run'}</h3><div>${esc(e.message)}</div></div>`; $('#go').disabled = false; }
  };
  $('#go').addEventListener('click', run);
  $('#box').addEventListener('click', (e) => { const b = e.target.closest('[data-q]'); if (b) { $('#t').value = b.dataset.q; $('#t').focus(); } });
  return () => { alive = false; if (stop) stop(); };
}
