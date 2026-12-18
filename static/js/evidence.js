import { $, api, esc, loading, failure, factsCard } from './lib.js';
import { labelsReady, recFor } from './labels.js';
import { KIND_CLS } from './data.js';

let drawer = null;
let lastFocus = null;

function ensure() {
  if (drawer) return drawer;
  drawer = document.createElement('div');
  drawer.innerHTML = '<div class="dscrim" id="dscrim"></div><aside class="drawer" id="drawer" role="dialog" aria-modal="true" aria-labelledby="drawer-title" hidden><div class="drawer-h"><div><div class="eyebrow" style="margin:0 0 4px">Evidence</div><h2 id="drawer-title"></h2></div><button class="icon-btn" id="dclose" aria-label="Close evidence"><svg viewBox="0 0 24 24" width="20" height="20"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></button></div><div class="drawer-b" id="drawer-b"></div></aside>';
  document.body.append(drawer);
  $('#dscrim').addEventListener('click', closeEvidence);
  $('#dclose').addEventListener('click', closeEvidence);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeEvidence(); });
  return drawer;
}

export function closeEvidence() {
  if (!drawer) return;
  $('#drawer').hidden = true; $('#dscrim').classList.remove('on');
  lastFocus?.focus?.();
}

const humanFact = (n) => String(n).replace(/_/g, ' ');
const sentence = (t) => { const x = String(t).replace(/_/g, ' '); return x.charAt(0).toUpperCase() + x.slice(1); };
const cell = (c, v) => {
  if (v === null || v === undefined || v === '') return '';
  const t = String(v);
  if (/_cited$/.test(c)) return /^(true|1)/i.test(t) ? 'Yes' : /^(false|0)/i.test(t) ? 'No' : t;
  if (/^[a-z]+(?:_[a-z0-9]+)+$/.test(t)) return sentence(t);
  if (/^[a-z]+$/.test(t) && t.length < 24 && /^(stalled|won|lost|open|pricing|product|webinar|email|nurture|qualified)$/.test(t)) return sentence(t);
  return t;
};
const colName = (c) => { const x = sentence(c).replace(/ aud$/i, ' (AUD)').replace(/\bid$/i, 'ID'); return x; };

function docBody(d) {
  return `<div class="row" style="margin-bottom:12px"><span class="chip ${KIND_CLS[d.kind] || ''}">${esc(({ demo: 'Demo call', loss: 'Loss review', reference: 'Reference call', scout: 'Scout finding', event: 'Event summary', web: 'Web page', enablement: 'Enablement', snapshot: 'LLM answer snapshot' })[d.kind] || 'Document')}</span><span class="xs muted">${d.chunk_count} passage${d.chunk_count === 1 ? '' : 's'} in this document</span></div>
    ${d.passages.map((p) => `<blockquote class="quote">${factsCard(p.text) || esc(p.text)}<footer>Passage ${esc(p.chunk_id)}</footer></blockquote>`).join('') || '<div class="state"><h3>No passages returned</h3></div>'}
    <details style="margin-top:14px"><summary class="small muted" style="cursor:pointer">Facts the platform extracted from this document (${d.facts.length})</summary>
      <table class="t" style="margin-top:8px"><tbody>${d.facts.map((f) => `<tr><td class="small" style="width:38%;font-weight:600">${esc(humanFact(f.fact_name))}</td><td class="small">${esc(f.fact_value)}</td></tr>`).join('')}</tbody></table></details>`;
}

function tableBody(t) {
  const cols = t.rows[0] ? Object.keys(t.rows[0]) : [];
  return `<p class="small muted" style="margin:0 0 10px">${t.matched ? 'Rows the card refers to' : 'Showing the table; no rows matched the reference exactly'} (${t.rows.length} of ${t.total}). Read live with SQL.</p>
    <div class="tablewrap" style="max-height:60vh"><table class="t"><thead><tr>${cols.map((c) => `<th>${esc(colName(c))}</th>`).join('')}</tr></thead><tbody>${t.rows.map((r) => `<tr>${cols.map((c) => `<td class="small">${esc(cell(c, r[c]))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}

export async function openEvidence(ev, q = '') {
  ensure();
  lastFocus = document.activeElement;
  await labelsReady();
  const title = ev.kind === 'doc' ? (recFor(ev.filename)?.label || ev.label) : ev.label;
  $('#drawer-title').textContent = title;
  $('#drawer').hidden = false; $('#dscrim').classList.add('on');
  const body = $('#drawer-b'); body.innerHTML = `<div class="state" style="padding:18px 0"><span class="spin"></span><div class="small muted" style="margin-top:8px">Reading from the platform</div></div>${loading(3, 70)}`;
  $('#dclose').focus();
  const go = async () => {
    try {
      if (ev.kind === 'doc') {
        const u = `/api/evidence/doc?name=${encodeURIComponent(ev.filename)}&q=${encodeURIComponent(q || ev.text || '')}`;
        let d = await api(u, { timeout: 45000 });
        if (!d.passages.length) d = await api(u, { timeout: 45000 });
        body.innerHTML = docBody(d);
      }
      else if (ev.kind === 'table') body.innerHTML = tableBody(await api(`/api/evidence/table?table=${encodeURIComponent(ev.table)}&ref=${encodeURIComponent(ev.text || '')}`, { timeout: 45000 }));
      else body.innerHTML = `<p>${esc(ev.text)}</p>`;
    } catch (e) { body.innerHTML = failure(e); $('#retry')?.addEventListener('click', go); }
  };
  await go();
}

export function wireEvidence(root, find) {
  root.addEventListener('click', (e) => {
    const b = e.target.closest('[data-ev]'); if (!b) return;
    const ev = find(b.dataset.ev); if (ev) openEvidence(ev, ev.q || '');
  });
}
