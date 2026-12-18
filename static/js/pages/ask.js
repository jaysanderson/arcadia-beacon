import { $, $$, esc, md, stream, ApiError, trunc, fmtSecs, factsCard } from '../lib.js';
import { openEvidence } from '../evidence.js';
import { labelsReady } from '../labels.js';

const STARTERS = [
  ['Cross-silo', 'Which objections came up in demos for accounts that stalled after the Q4 pricing campaign?'],
  ['Content gap', 'Which objections do buyers raise in calls that none of our web or enablement content addresses?'],
  ['Competitor', 'What are buyers saying about Corvexa, and what has Corvexa changed recently?'],
  ['AI visibility', 'Which buying questions do AI assistants answer by citing Corvexa instead of Arcadia?'],
  ['Pipeline', 'Which campaigns sourced the most pipeline for the money spent, and what did buyers in those deals say?'],
  ['Lost deal', 'Why did Drayfield Capital choose a competitor?'],
];
const KEY = 'beacon.ask.history.v1';
const hist = () => { try { return JSON.parse(localStorage.getItem(KEY) || '[]'); } catch { return []; } };
const saveHist = (q) => { const h = [{ q, at: Date.now() }, ...hist().filter((x) => x.q !== q)].slice(0, 10); try { localStorage.setItem(KEY, JSON.stringify(h)); } catch {} };

function annotate(text, sources) {
  const at = new Map();
  for (const s of sources) for (const [, b] of s.spans || []) { if (!at.has(b)) at.set(b, new Set()); at.get(b).add(s.n); }
  let out = text;
  for (const pos of [...at.keys()].sort((a, b) => b - a)) {
    if (pos > out.length) continue;
    const tok = '\u27e6' + [...at.get(pos)].sort((a, b) => a - b).join(',') + '\u27e7';
    out = out.slice(0, pos) + tok + out.slice(pos);
  }
  return out;
}
const strength = (r) => (r == null ? ['Retrieved', ''] : r >= 0.55 ? ['Strong match', 'green'] : r >= 0.25 ? ['Relevant', 'blue'] : ['Weak match', '']);

export async function render(root, { q }) {
  await labelsReady();
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Investigate</div><h1>Ask across everything</h1><p>Plain-language questions answered across call transcripts, web and enablement content, market findings and AI answer snapshots, with every claim tied to the passage it came from.</p></div></div>
    <div class="grid g-main-l"><div class="card" style="align-self:start"><div class="card-h"><h3>Recent questions</h3></div><div class="card-b hist" id="hist"></div></div>
    <div class="stack"><div class="card"><div class="card-b"><form class="askbar" id="f"><div style="flex:1"><label class="lbl" for="qi">Your question</label><textarea id="qi" maxlength="400" rows="1" placeholder="Ask about objections, campaigns, competitors or AI visibility" required></textarea></div>
      <button class="btn primary" id="go" style="height:52px;padding:0 22px">Ask</button><button class="btn" id="stop" type="button" style="height:52px;display:none">Stop</button></form>
      <div class="xs muted" style="margin-top:8px">Each question makes one model call, pinned to the cheapest capable tier. Answers cover the strongest matches; for a full count, use the Analytics or Message gap pages, which read every record with SQL. Press Enter to ask, Shift+Enter for a new line.</div></div></div>
      <div id="out"></div></div></div>`;
  const out = $('#out');
  const drawHist = () => { const h = hist(); $('#hist').innerHTML = h.length ? h.map((x, i) => `<button data-i="${i}">${esc(trunc(x.q, 80))}<small>${new Date(x.at).toLocaleString('en-AU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false })}</small></button>`).join('') : '<div class="small muted" style="padding:6px 10px">Questions you ask appear here (saved in this browser only).</div>'; };
  drawHist();
  const empty = () => { out.innerHTML = `<div class="eyebrow" style="margin:8px 0 12px">Try one of these</div><div class="suggest">${STARTERS.map(([k, t]) => `<button data-q="${esc(t)}"><small>${k}</small>${esc(t)}</button>`).join('')}</div>`; };
  empty();
  let ctl = null;

  async function ask(query) {
    if (ctl) ctl.abort();
    ctl = new AbortController();
    saveHist(query); drawHist();
    $('#go').disabled = true; $('#stop').style.display = ''; $('#qi').value = query;
    out.innerHTML = `<div class="card"><div class="card-b"><div class="thread"><div class="q">${esc(query)}</div><div class="answer" id="ans"><span class="spin"></span> <span class="muted small">Searching calls, content and findings</span></div><div class="meta" id="meta"></div></div></div></div><div id="srcs"></div>`;
    let text = '', t0 = performance.now(), sources = null, final = null;
    const ans = $('#ans');
    try {
      await stream('/api/answer', { body: { query }, signal: ctl.signal, timeout: 100000, stall: 40000, onEvent: (e) => {
        if (e.type === 'delta') { text = e.full != null ? e.full : text + (e.text || ''); ans.innerHTML = md(text) + '<span class="cursor"></span>'; }
        else if (e.type === 'sources') { sources = e; final = e.answer || text; }
        else if (e.type === 'error') throw new ApiError(e.error, 502);
      } });
      if (!text && !final) { ans.innerHTML = '<span class="muted">The platform returned no answer. Try rephrasing the question.</span>'; }
      else paintFinal(query, final || text, sources, performance.now() - t0);
    } catch (e) {
      if (e.status === 0 && e.message === 'Stopped') { ans.innerHTML = md(text) + '<p class="small muted">Stopped.</p>'; }
      else { ans.innerHTML = (text ? md(text) : '') + `<div class="state err" role="alert"><h3>${e.status === 429 ? 'Demo budget guard' : 'The answer did not finish'}</h3><div>${esc(e.message)}</div>${e.status === 429 ? '' : '<button class="btn sm" id="again">Ask again</button>'}</div>`; $('#again')?.addEventListener('click', () => ask(query)); }
    } finally { $('#go').disabled = false; $('#stop').style.display = 'none'; ctl = null; }
  }

  function paintFinal(query, text, s, ms) {
    const srcs = s?.sources || [];
    $('#ans').innerHTML = md(annotate(text, srcs));
    const cited = srcs.filter((x) => (x.spans || []).length).length;
    $('#meta').innerHTML = `<span>Answered in ${fmtSecs(ms)}</span><span>${srcs.length} passages retrieved, ${cited} cited</span><span><a href="#/">What would you do about this? See the Action board</a></span>${s?.model_ok === false ? `<span class="chip red">Model mismatch: platform used ${esc(s.model_echo)}</span>` : `<span class="chip green">Model pinned: ${esc(s?.model_echo || 'gemini-2.5-flash-lite')}</span>`}`;
    $('#srcs').innerHTML = srcs.length ? `<div class="card" style="margin-top:18px"><div class="card-h"><div><h3>Sources</h3><div class="sub">Select a number in the answer to jump to its source. Open any source to read the passage and the facts extracted from it.</div></div></div><div class="card-b"><div class="stack" style="gap:12px">${srcs.map((x) => { const [lab, cls] = strength(x.rerank); const cit = (x.spans || []).length; return `<div class="src" id="src-${x.n}" style="${cit ? '' : 'opacity:.72'}"><div class="row" style="justify-content:space-between"><div><span class="nn">${x.n}</span><b>${esc(x.title)}</b> <span class="muted small">${esc(trunc(x.ref, 54))}</span></div><div class="row"><span class="chip ${cls}">${lab}</span>${cit ? '' : '<span class="chip">Retrieved, not cited</span>'}</div></div><div class="ex ${factsCard(x.text) ? 'kvbox' : ''}">${factsCard(x.text) || esc(x.text.trim())}</div><div class="row" style="margin-top:8px"><button class="btn sm" data-open="${esc(x.filename)}" data-q="${esc(x.text.trim().slice(0, 160))}">Read in context &rarr;</button></div></div>`; }).join('')}</div></div></div>` : '';
  }

  out.addEventListener('click', (e) => {
    const o = e.target.closest('[data-open]'); if (o) { openEvidence({ kind: 'doc', filename: o.dataset.open, label: o.dataset.open }, o.dataset.q); return; }
    const b = e.target.closest('[data-q]'); if (b) { ask(b.dataset.q); return; }
    const c = e.target.closest('sup.cite[data-n]');
    if (c) { const el = document.getElementById(`src-${c.dataset.n}`); if (el) { el.scrollIntoView({ behavior: 'smooth', block: 'center' }); el.classList.add('hl'); setTimeout(() => el.classList.remove('hl'), 2200); } }
  });
  $('#hist').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) ask(hist()[+b.dataset.i].q); });
  $('#f').addEventListener('submit', (e) => { e.preventDefault(); const v = $('#qi').value.trim(); if (v) ask(v); });
  $('#qi').addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('#f').requestSubmit(); } });
  $('#stop').addEventListener('click', () => ctl && ctl.abort());
  if (q.get('q')) ask(q.get('q'));
  return () => ctl && ctl.abort();
}
