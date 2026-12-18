import { $, $$, api, esc, md, stream, loading, failure, fmtTime, toast } from '../lib.js';
import { labelsReady, recFor, labelFor } from '../labels.js';
import { openEvidence } from '../evidence.js';

export async function render(root) {
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Automate</div><h1>QBR studio</h1><p>Have the platform plan, write, review and assemble the quarterly marketing review from your campaigns, calls, content and AI-visibility data, with every claim cited back to its source.</p></div></div>
    <div class="grid g-main-l"><div class="stack" style="align-self:start"><div class="card"><div class="card-b"><h3 style="font:600 16px var(--sans);margin-bottom:6px">Quarterly business review</h3>
      <p class="small muted">Campaign return on spend, what buyers said in calls against what the content says, and AI visibility against Corvexa, written as a four-section document. Takes about five to fifteen minutes, most of it the platform's own review pass.</p>
      <button class="btn primary" id="go" style="width:100%">Draft the QBR</button>
      <p class="xs muted" style="margin:10px 0 0">Cost on the cheapest model tier: one outline, four sections, one review and one build, a few US cents in total. The document's model is pinned and read back before anything is generated.</p></div></div>
      <div class="card"><div class="card-h"><h3>Progress</h3></div><div class="card-b"><div class="stepper" id="steps"><div class="small muted">Nothing running.</div></div></div></div>
      <div class="card"><div class="card-h"><h3>Documents on the platform</h3></div><div class="card-b" style="padding-top:8px" id="docs">${loading(2, 36)}</div></div></div>
    <div class="card" style="min-height:420px"><div class="card-h"><div><h3 id="dt">Document</h3><div class="sub" id="ds">The QBR appears here as the platform writes it.</div></div><div class="row"><button class="btn sm" id="dl" disabled>Download markdown</button></div></div><div class="card-b"><div id="doc"><div class="state"><h3>No QBR drafted yet</h3><div>Press Draft the QBR to watch the pipeline run live.</div></div></div></div></div></div>`;

  let held = null, ctl = null, md0 = '', idx = {}, total = 0, byid = {}, alive = true;
  try { await labelsReady(); const rows = await api('/api/catalogue', { timeout: 40000 }); byid = Object.fromEntries(rows.map((r) => [r.id, r])); } catch {}
  const cites = new Map();
  const normL = (t) => String(t || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
  const resolve = (label) => { const n = normL(label); if (n.length < 4) return null; const r = Object.values(byid).find((x) => normL(x.label) === n || normL(x.filename).startsWith(n) || (n.length >= 8 && normL(x.label).includes(n))); return r ? r.id : null; };
  const FTOK = /\[?(?:documents?:\s*)?\b((?:DEMO|LOSS|REF|SF|EVT|SNAP|WEB|DOC)-[A-Za-z0-9_\-]*[A-Za-z0-9](?:\.txt)?)\]?/g;
  const tokenise = (t) => String(t || '').replace(FTOK, (m, tok) => { const r = recFor(tok); return r ? `[${r.id}]` : m; });
  const cite = (rid) => { const c = byid[rid]; if (!cites.has(rid)) cites.set(rid, { n: cites.size + 1, title: c ? c.label : rid, id: rid, filename: c?.filename }); return cites.get(rid); };

  const openCite = (el) => {
    if (el.dataset.rid) { const r = byid[el.dataset.rid]; if (r) openEvidence({ kind: 'doc', filename: r.filename, label: r.label }, ''); return; }
    const fn = refTarget[el.dataset.ref]; if (fn) openEvidence({ kind: 'doc', filename: fn, label: fn }, '');
  };
  $('#doc').addEventListener('click', (e) => { const el = e.target.closest('sup.cite[data-rid], sup.cite[data-ref]'); if (el) openCite(el); });
  $('#doc').addEventListener('keydown', (e) => { const el = e.target.closest && e.target.closest('sup.cite'); if (el && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); openCite(el); } });
  const refTarget = {};
  const stepDefs = () => [['create', 'Create the document'], ['pin', 'Pin the model and read it back'], ['outline', 'Plan the sections'], ...Array.from({ length: total }, (_, i) => [`w${i}`, `Write section ${i + 1}`]), ['review', 'Review for consistency'], ['build', 'Build and export']];
  const state = {};
  const drawSteps = () => { if (!Object.keys(state).length) return; $('#steps').innerHTML = stepDefs().map(([k, l], i) => { const s = state[k] || {}; return `<div class="stp ${s.st || ''}"><div class="b">${s.st === 'done' ? '&#10003;' : s.st === 'fail' ? '!' : i + 1}</div><div>${esc(s.label || l)}${s.note ? `<small>${esc(s.note)}</small>` : ''}</div></div>`; }).join(''); };
  const set = (k, st, note, label) => { state[k] = { st, note, label: label || state[k]?.label }; drawSteps(); };

  const advisory = (v) => {
    const probs = (v && v.problems) || [];
    const rev = (v && v.review) || [];
    const bad = probs.length ? `<div class="state err" role="alert" style="margin:0 0 16px;text-align:left"><h3>This draft did not pass its quality checks</h3><ul style="margin:6px 0 0 18px">${probs.map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>` : '';
    const good = rev.length ? `<details style="margin:18px 0 0"><summary class="small muted" style="cursor:pointer">Platform review: ${rev.length} suggestion${rev.length === 1 ? '' : 's'} on this draft</summary><ul class="small" style="margin:8px 0 0 18px">${rev.map((r) => `<li><b>${esc(r.section)}</b> (${esc(r.type)}, ${esc(r.importance)}): ${esc(r.note)}</li>`).join('')}</ul></details>` : '';
    return { bad, good };
  };

  function paintDoc(markdown, v) {
    cites.clear();
    Object.keys(refTarget).forEach((k) => { refTarget[k] = undefined; });
    const linked = markdown.replace(/^\s*(\d+)\.\s+(\S+\.txt)\.?\s*$/gim, (_, n, fn) => {
      const c = recFor(fn); if (c) refTarget[n] = c.filename;
      return c ? `${n}. [${labelFor(fn)}](#/doc/${c.filename})` : `${n}. ${labelFor(fn)}`;
    });
    const html = md(tokenise(linked), { cite, resolve });
    const refs = [...cites.values()];
    const adv = advisory(v);
    $('#doc').innerHTML = `${adv.bad}<div class="doc md">${html}${refs.length ? `<h2>Sources</h2><ul style="list-style:none;padding:0">${refs.map((r) => `<li><b>${r.n}.</b> <a href="#/doc/${esc(r.filename || '')}">${esc(r.title)}</a></li>`).join('')}</ul>` : ''}</div>`;
    if (adv.good) $('#doc').insertAdjacentHTML('beforeend', adv.good);
    $$('#doc sup.cite').forEach((el) => { el.tabIndex = 0; el.setAttribute('role', 'link'); if (el.dataset.ref) el.title = `Open source ${el.dataset.ref}`; });
    md0 = markdown;
    $('#dl').disabled = !!(v && (v.problems || []).length);
  }

  async function run() {
    if (ctl) ctl.abort(); ctl = new AbortController();
    Object.keys(state).forEach((k) => delete state[k]); idx = {}; total = 0; md0 = ''; $('#dl').disabled = true;
    $('#go').disabled = true; $('#steps').innerHTML = '<div class="small muted"><span class="spin"></span> Starting</div>';
    $('#doc').innerHTML = '<div class="state"><span class="spin"></span><div>Starting the pipeline</div></div>'; $('#dt').textContent = 'Quarterly business review'; $('#ds').textContent = 'Writing live on the platform';
    let sections = [];
    try {
      const s = await api('/api/studio/start', { method: 'POST', timeout: 20000 });
      if (s.resumed) toast('A QBR draft is already running, so you are watching that one.');
      await stream(`/api/studio/jobs/${s.job}`, { method: 'GET', signal: ctl.signal, timeout: 480000, stall: 70000, onEvent: (e) => {
        if (e.step === 'create') set('create', 'done', 'Document created on the platform');
        else if (e.step === 'pin') set('pin', 'done', `Model ${e.model} confirmed by reading it back (the platform defaults new documents to a premium model)`);
        else if (e.step === 'outline') {
          if (e.status === 'running') set('outline', 'run', e.reasoning || e.note);
          else if (e.status === 'section') { sections.push(e); }
          else if (e.status === 'done') { total = e.count; set('outline', 'done', `${e.count} sections planned`); showPlan(sections.slice(0, e.count)); }
        } else if (e.step === 'write') {
          const k = `w${e.idx}`;
          if (e.status === 'start') { set(k, 'run', 'Searching the project and writing', `Write: ${e.title}`); startSection(e.idx, e.title); }
          else if (e.status === 'text') { idx[e.idx] = e.full || ''; const el = $(`#sec-${e.idx}`); if (el) { cites.clear(); el.innerHTML = md(tokenise(idx[e.idx]), { cite, resolve }); } }
          else if (e.status === 'done') { set(k, (e.defects || []).length ? 'fail' : 'done', (e.defects || []).length ? `Needs attention: ${e.defects[0]}` : `${e.n_citations || 0} citations`, `Write: ${e.title}`); finishSection(e.idx, e.markdown); }
        } else if (e.step === 'review') set('review', e.status === 'done' ? 'done' : 'run', e.note);
        else if (e.step === 'build') set('build', e.status === 'done' ? 'done' : 'run', e.note);
        else if (e.step === 'finish') {
          if (e.status === 'attention') {
            held = e;
            $('#ds').textContent = 'Held back by the quality checks';
            $('#doc').innerHTML = `<div class="state err" role="alert"><h3>This draft did not pass its quality checks</h3><div style="text-align:left;max-width:560px;margin:8px auto 0"><ul style="margin:0 0 0 18px">${(e.validation.problems || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul>${(e.validation.review || []).length ? `<p class="small muted" style="margin-top:10px">The platform's own review also made ${e.validation.review.length} suggestion${e.validation.review.length === 1 ? '' : 's'}; they show with the draft.</p>` : ''}</div><div class="row" style="justify-content:center;margin-top:14px"><button class="btn primary" id="again2">Draft again</button><button class="btn" id="viewany">View anyway</button></div></div>`;
            $('#again2')?.addEventListener('click', run);
            $('#viewany')?.addEventListener('click', () => { $('#ds').textContent = 'Shown despite failing its quality checks'; paintDoc(held.markdown, held.validation); });
          } else { $('#ds').textContent = 'Assembled and exported by the platform'; paintDoc(e.markdown, e.validation); }
        }
        else if (e.step === 'error') { const run0 = Object.entries(state).find(([, v]) => v.st === 'run'); if (run0) set(run0[0], 'fail', e.note); throw new Error(e.note); }
      } });
    } catch (e) {
      if (e.message === 'Stopped') return;
      $('#ds').textContent = 'Stopped';
      $('#doc').insertAdjacentHTML('beforeend', `<div class="state err" role="alert" style="margin-top:14px"><h3>${e.status === 429 ? 'Demo budget guard' : 'The QBR did not complete'}</h3><div>${esc(e.message)}</div>${e.status === 429 ? '' : '<button class="btn sm" id="again">Try again</button>'}</div>`);
      $('#again')?.addEventListener('click', run);
    } finally { $('#go').disabled = false; loadDocs(); }
  }
  const showPlan = (secs) => { $('#doc').innerHTML = `<div class="doc md"><h3>Outline planned by the platform</h3>${secs.map((s, i) => `<div style="padding:10px 0;border-bottom:1px solid var(--line-2)"><b>${i + 1}. ${esc(s.title)}</b><div class="small muted">${esc(s.purpose || '')}</div></div>`).join('')}<div id="live"></div></div>`; };
  const startSection = (i, title) => { const ex = $(`#sec-${i}`); if (ex) { ex.innerHTML = ''; return; } $('#live')?.insertAdjacentHTML('beforeend', `<h3 style="margin-top:18px">${i + 1}. ${esc(title)}</h3><div class="md streamtxt" id="sec-${i}"></div>`); };
  const finishSection = (i, markdown) => { const el = $(`#sec-${i}`); if (el) { cites.clear(); el.outerHTML = `<div class="md" id="sec-${i}">${md(tokenise(markdown), { cite, resolve })}</div>`; } };

  async function loadDocs() {
    if (!alive) return;
    try {
      const d = await api('/api/studio/docs', { timeout: 30000 });
      $('#docs').innerHTML = d.length ? d.slice().sort((a, b) => (b.updated || '').localeCompare(a.updated || '')).slice(0, 6).map((x) => `<div class="row" style="justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--line-2)"><div style="min-width:0"><div class="small" style="font-weight:600;color:var(--ink);overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${esc(x.title)}">${esc(x.title)}</div><div class="xs muted">${esc(fmtTime(x.updated))}</div></div><span class="chip ${x.check?.ok ? 'green' : 'red'}" title="${esc((x.check?.problems || []).join('; ') || 'Passed the quality checks')}">${x.check?.ok ? 'Passed checks' : 'Held back'}</span><button class="btn sm" data-id="${x.id}">Open</button></div>`).join('') : '<div class="small muted">No documents yet.</div>';
    } catch (e) { $('#docs').innerHTML = `<div class="small muted">Could not list documents: ${esc(e.message)}</div>`; }
  }
  $('#docs').addEventListener('click', async (e) => {
    const b = e.target.closest('button[data-id]'); if (!b) return; b.disabled = true;
    try { const r = await fetch(`/api/studio/docs/${b.dataset.id}/export`); if (!r.ok) throw new Error((await r.json()).error); $('#dt').textContent = 'Document'; $('#ds').textContent = 'Exported from the platform'; const txt = await r.text(); let v = null; try { const c = await fetch(`/api/studio/docs/${b.dataset.id}/check`); if (c.ok) v = await c.json(); } catch {} paintDoc(txt, v); }
    catch (err) { toast(err.message || 'Could not export that document', true); } finally { b.disabled = false; }
  });
  $('#dl').addEventListener('click', () => { const u = URL.createObjectURL(new Blob([md0], { type: 'text/markdown' })); const a = document.createElement('a'); a.href = u; a.download = 'beacon-qbr.md'; a.click(); URL.revokeObjectURL(u); });
  $('#go').addEventListener('click', run);
  loadDocs();
  return () => { alive = false; if (ctl) ctl.abort(); };
}
