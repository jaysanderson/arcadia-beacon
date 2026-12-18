import { $, $$, api, esc, failure, loading, trunc } from '../lib.js';
import { labelsReady } from '../labels.js';
import { openEvidence } from '../evidence.js';

const nice = (c) => String(c).charAt(0).toUpperCase() + String(c).slice(1);
const SENT = (s) => (/^positive/i.test(s) ? 'green' : /^negative/i.test(s) ? 'red' : /^mixed/i.test(s) ? 'amber' : '');

export async function render(root) {
  await labelsReady();
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Investigate</div><h1>Message gap</h1>
    <p>What buyers push back on in calls, set against what your web and enablement content actually says. The left column is what the market is telling you; the right is what you have published. Gaps are where a rewrite pays back fastest.</p></div></div>
    <div id="body">${loading(3, 180)}</div>`;
  let d = null, sel = null;
  const draw = () => {
    if (!d.themes.length) { $('#body').innerHTML = '<div class="state"><h3>No objections extracted yet</h3></div>'; return; }
    const maxC = Math.max(...d.themes.map((t) => t.calls_n), 1);
    $('#body').innerHTML = `<div class="card"><div class="card-h"><div><h2>Objection themes against content coverage</h2><div class="sub">Counted from the facts the platform extracted from ${d.calls_total} call transcripts and ${d.content_total} content pieces. Select a theme to see both sides.</div></div></div>
      <div class="card-b" style="padding-top:8px"><div class="tablewrap" style="max-height:none"><table class="t gapt"><thead><tr><th>Theme</th><th>Gap</th><th>Calls raising it</th><th>Content pieces that address it</th></tr></thead><tbody>${d.themes.map((t) => {
        const gap = t.content_n === 0 ? ['red', 'Not addressed anywhere'] : t.content_n < t.calls_n ? ['amber', 'Thin coverage'] : ['green', 'Covered'];
        return `<tr class="click ${sel === t.theme ? 'sel' : ''}" tabindex="0" data-t="${esc(t.theme)}"><td class="title">${esc(nice(t.theme))}</td><td><span class="chip ${gap[0]}">${gap[1]}</span></td><td><div class="hbar" style="grid-template-columns:1fr 40px"><span class="tr"><i style="width:${(t.calls_n / maxC) * 100}%"></i></span><span class="n" style="text-align:right;font-weight:700">${t.calls_n}</span></div></td><td><b>${t.content_n}</b> <span class="muted small">of ${d.content_total}</span></td></tr>`;
      }).join('')}</tbody></table></div></div></div>
      <div id="drill" style="margin-top:18px"></div>
      <div class="marker neutral" style="margin-top:18px"><div><b>How this is measured.</b> An objection is grouped by the theme its extracted text starts with. A content piece counts as addressing a theme when the platform extracted an addressed objection of that theme from it. These are model-extracted facts, so open the documents to confirm. <a href="#/">See the matching cards on the Action board.</a></div></div>`;
    if (sel) drill(sel, false);
  };
  const drill = (theme, scroll = true) => {
    sel = theme;
    $$('.gapt tr.click').forEach((r) => r.classList.toggle('sel', r.dataset.t === theme));
    const t = d.themes.find((x) => x.theme === theme);
    const groups = {};
    for (const c of t.calls) (groups[c.objection] = groups[c.objection] || []).push(c);
    $('#drill').innerHTML = `<div class="grid g2"><div class="card"><div class="card-h"><div><h3>${esc(nice(theme))}: what buyers said</h3><div class="sub">${t.calls_n} call${t.calls_n === 1 ? '' : 's'}</div></div></div><div class="card-b"><div class="stack" style="gap:14px">${Object.entries(groups).map(([ob, cs]) => `<div><div style="font-weight:600;color:var(--ink)">${esc(String(ob).replace(/^[a-z_ ]{3,24}:\s*/i, ''))}</div><div class="evs" style="margin-top:8px">${cs.map((c) => `<button class="evchip doc" data-call="${esc(c.filename)}" data-q="${esc(ob)}" title="${esc(c.next_step || '')}">&#9776; ${esc(trunc(c.label, 50))}</button>`).join('')}</div><div class="small muted" style="margin-top:6px">${cs.map((c) => `${esc(c.account || '')}${c.sentiment ? ` (${esc(String(c.sentiment).split(/[ :.-]/)[0])})` : ''}`).join(' - ')}</div></div>`).join('')}</div></div></div>
      <div class="card"><div class="card-h"><div><h3>${esc(nice(theme))}: what you have published</h3><div class="sub">${t.content_n} of ${d.content_total} content pieces address it</div></div></div><div class="card-b"><div class="stack" style="gap:10px">${t.content.map((c) => `<div class="row" style="justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap"><div><button class="evchip doc" data-cont="${esc(c.filename)}" data-q="${esc(theme)}">&#9776; ${esc(trunc(c.label, 52))}</button>${c.updated ? `<div class="xs muted" style="margin-top:4px">Updated ${esc(String(c.updated).slice(0, 10))}</div>` : ''}</div><span class="chip ${c.addresses ? 'green' : 'red'}">${c.addresses ? 'Addresses it' : 'Silent on it'}</span></div>`).join('')}</div>
      ${t.content_n === 0 ? `<div class="marker" style="margin-top:14px"><div><b>A gap with a price on it.</b> Buyers raise this in ${t.calls_n} call${t.calls_n === 1 ? '' : 's'} and none of your published content answers it. Open the matching card on the <a href="#/">Action board</a> for the recommended fix.</div></div>` : ''}</div></div></div>`;
    $$('#drill [data-call]').forEach((b) => b.addEventListener('click', () => openEvidence({ kind: 'doc', filename: b.dataset.call, label: b.textContent.trim() }, b.dataset.q)));
    $$('#drill [data-cont]').forEach((b) => b.addEventListener('click', () => openEvidence({ kind: 'doc', filename: b.dataset.cont, label: b.textContent.trim() }, b.dataset.q)));
    if (scroll) $('#drill').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  };
  const load = async () => {
    try { d = await api('/api/gap', { timeout: 60000 }); const first = d.themes.find((t) => t.content_n === 0) || d.themes[0]; if (first) sel = first.theme; draw(); }
    catch (e) { $('#body').innerHTML = failure(e); $('#retry')?.addEventListener('click', () => { $('#body').innerHTML = loading(3, 180); load(); }); }
  };
  $('#body').addEventListener('click', (e) => { const r = e.target.closest('tr.click'); if (r) drill(r.dataset.t); });
  $('#body').addEventListener('keydown', (e) => { const r = e.target.closest('tr.click'); if (r && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); drill(r.dataset.t); } });
  await load();
}
