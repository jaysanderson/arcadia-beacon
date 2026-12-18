import { $, $$, api, esc, failure, loading, fmtTime } from '../lib.js';
import { fmtDay } from '../data.js';
import { labelsReady } from '../labels.js';
import { openEvidence } from '../evidence.js';
import { renderRun, pollRun } from '../agentpanel.js';

export async function render(root) {
  await labelsReady();
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Investigate</div><h1>Signals</h1>
    <p>Competitor and market findings held in the project as dated, source-tagged documents, and the insight agent that can read them alongside your own data. It can run on a weekly schedule; in this demo the schedule is off and runs are fired on demand.</p></div></div>
    <div class="grid g-main"><div class="stack"><div class="card"><div class="card-h"><div><h2>Market and competitor feed</h2><div class="sub">Each card is a document in the project. Select one to read the passages and the facts extracted from it.</div></div></div><div class="card-b" id="feed">${loading(3, 110)}</div></div></div>
    <div class="stack" style="align-self:start"><div class="card"><div class="card-h"><div><h3>Insight agent</h3><div class="sub">Scheduled weekly, switched off on purpose</div></div></div><div class="card-b" id="agent">${loading(2, 60)}</div></div>
      <div class="card"><div class="card-h"><div><h3>Run trace</h3><div class="sub" id="rsub">Fire a run to see every step</div></div></div><div class="card-b" id="trace"><div class="small muted">The trace is the receipt: every query the agent ran, what it cost, and what it returned.</div></div></div></div></div>`;
  let items = [], alive = true, stop = null;
  const loadFeed = async () => {
    try {
      const d = await api('/api/signals', { timeout: 60000 });
      items = d.items;
      $('#feed').innerHTML = items.length ? `<div class="stack" style="gap:12px">${items.map((s, i) => `<article class="sig"><div class="row" style="justify-content:space-between"><div class="row" style="gap:8px"><span class="chip amber">${esc((s.signal_type || 'Finding').replace(/_/g, ' '))}</span>${s.competitor && !/^none/i.test(s.competitor) ? `<span class="chip red">${esc(s.competitor)}</span>` : ''}</div><time class="xs muted">${esc(fmtDay(s.date))}</time></div>
        <button class="sig-title" data-i="${i}">${esc(s.label)}</button><p class="small muted" style="margin:6px 0 0">${esc(s.excerpt)}${s.excerpt.length >= 600 ? '...' : ''}</p></article>`).join('')}</div>
        <div class="marker neutral" style="margin-top:16px"><div><b>Where these come from.</b> They are synthetic findings loaded into the project as documents. Once they are there, the platform makes them searchable, citable and available to the weekly agent like any other source.</div></div>` : '<div class="state"><h3>No findings loaded yet</h3><div>The next data load adds the remaining market findings.</div></div>';
    } catch (e) { $('#feed').innerHTML = failure(e); $('#retry')?.addEventListener('click', loadFeed); }
  };
  const loadAgent = async () => {
    try {
      const d = await api('/api/agents', { timeout: 40000 });
      const a = d.agents.find((x) => x.fixed_prompt);
      if (!a) { $('#agent').innerHTML = '<div class="small muted">The insight agent is not on the platform yet.</div>'; return; }
      $('#agent').innerHTML = `<div class="row" style="gap:6px;margin-bottom:8px"><span class="chip blue">Scheduled agent</span><span class="chip ${a.enabled ? 'green' : 'amber'}">${a.enabled ? 'Schedule on' : 'Dormant by design'}</span><span class="chip">${esc(a.model_id || '')}</span></div>
        <p class="small" style="margin:0 0 8px">${esc(a.description || 'Reads campaigns, pipeline, calls, content and AI visibility, then returns findings with evidence and a recommended action.')}</p>
        <div class="small"><b>Schedule:</b> ${a.schedule_text ? esc(a.schedule_text) : 'None. Runs when asked.'}</div>
        <details style="margin:8px 0"><summary class="small muted" style="cursor:pointer">System prompt</summary><p class="small" style="white-space:pre-wrap;background:#f2f4f7;padding:10px 12px;border-radius:8px;margin:8px 0 0;max-height:240px;overflow:auto">${esc(a.system_prompt || '')}</p></details>
        <button class="btn primary" id="fire" data-id="${a.id}" style="width:100%;margin-top:6px">Fire a test run now</button>
        <p class="xs muted" style="margin:8px 0 0">One agent run on the cheapest model: it runs four queries, then writes its findings. One to two minutes, up to about one US cent. The weekly schedule is off on purpose, so this demo never acts on its own.</p>
        <div id="runs" style="margin-top:12px"></div>`;
      const runs = d.runs.filter((r) => r.agent_id === a.id);
      $('#runs').innerHTML = runs.length ? `<div class="xs muted lbl2">Recent runs</div>${runs.slice(0, 5).map((r) => `<button class="runrow" data-run="${r.id}" data-agent="${r.agent_id}"><span>${esc(fmtTime(r.started))}</span><span class="chip ${r.status === 'succeeded' ? 'green' : r.status === 'failed' ? 'red' : 'amber'}">${esc(r.status)}</span></button>`).join('')}` : '';
      $('#fire').addEventListener('click', fire);
    } catch (e) { $('#agent').innerHTML = failure(e); $('#retry')?.addEventListener('click', loadAgent); }
  };
  const show = (agentId, runId) => {
    if (stop) stop();
    $('#trace').innerHTML = loading(3, 36);
    stop = pollRun(agentId, runId, (u) => {
      if (!alive) return;
      if (u.error) { $('#trace').innerHTML = failure(u.error); $('#retry')?.addEventListener('click', () => show(agentId, runId)); return; }
      $('#trace').innerHTML = renderRun(u.run) + (u.live && u.secs > 60 ? `<div class="state" style="margin-top:12px"><h3>Still running after ${u.secs} seconds</h3><div>Slower than usual. The platform keeps working and the cost shows here when it finishes.</div></div>` : '') + (u.capped ? '<div class="state err"><h3>This page has stopped checking</h3><div>Open the run again from the list in a moment; nothing is lost.</div></div>' : '');
      $('#rsub').textContent = u.live ? `Running on the platform - ${u.secs} s elapsed` : `Finished ${fmtTime(u.run.finished)}`;
    });
  };
  async function fire() {
    const b = $('#fire'); b.disabled = true;
    try { const r = await api(`/api/agents/${b.dataset.id}/fire`, { method: 'POST', body: {}, timeout: 40000 }); $('#rsub').textContent = `Queued on the platform (model ${r.model})`; show(b.dataset.id, r.run_id); }
    catch (e) { $('#trace').innerHTML = `<div class="state err" role="alert"><h3>${e.status === 429 ? 'Demo budget guard' : 'Could not start the run'}</h3><div>${esc(e.message)}</div></div>`; }
    finally { b.disabled = false; }
  }
  $('#feed').addEventListener('click', (e) => { const b = e.target.closest('.sig-title'); if (b) { const s = items[+b.dataset.i]; openEvidence({ kind: 'doc', filename: s.filename, label: s.label }, s.excerpt); } });
  $('#agent').addEventListener('click', (e) => { const r = e.target.closest('.runrow'); if (r) show(r.dataset.agent, r.dataset.run); });
  await Promise.all([loadFeed(), loadAgent()]);
  return () => { alive = false; if (stop) stop(); };
}
