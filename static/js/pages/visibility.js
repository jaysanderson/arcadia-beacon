import { $, $$, api, esc, failure, loading } from '../lib.js';
import { fmtDay } from '../data.js';
import { labelsReady } from '../labels.js';
import { openEvidence } from '../evidence.js';

const nice = (c) => { const t = String(c).replace(/_/g, ' '); return t.charAt(0).toUpperCase() + t.slice(1); };
const pct = (n, d) => (d ? Math.round((n / d) * 100) : 0);
const yes = (v) => String(v).toLowerCase().startsWith('true');

function spark(c) {
  const pts = c.by_date;
  if (pts.length < 2) return '<div class="xs muted" style="margin-top:8px">One probe date so far; a trend needs two.</div>';
  const W = 220, H = 56, x = (i) => 8 + (i * (W - 16)) / (pts.length - 1), y = (v) => H - 8 - (v / 100) * (H - 16);
  const line = (key, col) => `<polyline fill="none" stroke="${col}" stroke-width="2.2" points="${pts.map((p, i) => `${x(i)},${y(pct(p[key], p.probes))}`).join(' ')}"/>${pts.map((p, i) => `<circle cx="${x(i)}" cy="${y(pct(p[key], p.probes))}" r="3" fill="${col}"/>`).join('')}`;
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="Citation share by probe date">${line('corvexa', '#f97316')}${line('arcadia', '#5b4cf0')}</svg><div class="row xs muted" style="justify-content:space-between"><span>${esc(fmtDay(pts[0].date))}</span><span>${esc(fmtDay(pts[pts.length - 1].date))}</span></div>`;
}

export async function render(root) {
  await labelsReady();
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Investigate</div><h1>LLM visibility</h1>
    <p>When a buyer asks an AI assistant a buying question, whose content does it cite? Each probe asks one assistant one question and records who was cited, grouped here by buying-question category. Select a category to see every probe and the answer snapshots behind it.</p></div></div>
    <div id="body">${loading(3, 200)}</div>`;
  let data = null, sel = null;
  const draw = () => {
    const cats = data.categories;
    if (!cats.length) { $('#body').innerHTML = '<div class="state"><h3>No probe data loaded yet</h3><div>The next data load adds the remaining probes.</div></div>'; return; }
    const totA = cats.reduce((s, c) => s + c.arcadia, 0), totC = cats.reduce((s, c) => s + c.corvexa, 0), totP = cats.reduce((s, c) => s + c.probes, 0);
    $('#body').innerHTML = `<div class="kpis" style="grid-template-columns:repeat(auto-fit,minmax(200px,1fr))"><div class="kpi"><div class="v">${pct(totA, totP)}<small>%</small></div><div class="l">of ${totP} probes cite Arcadia</div></div><div class="kpi comp"><div class="v">${pct(totC, totP)}<small>%</small></div><div class="l">of ${totP} probes cite Corvexa</div></div><div class="kpi"><div class="v">${cats.length}</div><div class="l">buying-question categories probed</div></div></div>
      <div class="grid g2">${cats.map((c) => {
        const a = pct(c.arcadia, c.probes), v = pct(c.corvexa, c.probes);
        const owner = c.corvexa > c.arcadia ? ['orange', 'Corvexa leads'] : c.arcadia > c.corvexa ? ['green', 'Arcadia leads'] : ['', 'Contested'];
        return `<div tabindex="0" role="button" class="card vcat ${sel === c.category ? 'sel' : ''}" data-c="${esc(c.category)}"><div class="card-h"><div><h3>${esc(nice(c.category))}</h3><div class="sub">${c.probes} probe${c.probes === 1 ? '' : 's'}</div></div><span class="chip ${owner[0]}">${owner[1]}</span></div>
          <div class="card-b"><div class="vbar"><span>Arcadia</span><i class="tr"><b style="width:${a}%;background:#5b4cf0"></b></i><em>${c.arcadia} (${a}%)</em></div><div class="vbar"><span>Corvexa</span><i class="tr"><b style="width:${v}%;background:#f97316"></b></i><em>${c.corvexa} (${v}%)</em></div>${spark(c)}<div class="xs muted" style="margin-top:4px"><span style="color:#5b4cf0">&#9632;</span> Arcadia <span style="color:#f97316;margin-left:8px">&#9632;</span> Corvexa, share of probes citing each, by probe date</div></div></div>`;
      }).join('')}</div>
      <div id="drill" style="margin-top:18px"></div>
      <div class="marker neutral" style="margin-top:18px"><div><b>What this is.</b> The probe results and the assistants' answers are synthetic and disclosed. The probes are read from a structured table with SQL; the snapshots are documents the platform has chunked and indexed, so each citation resolves to the text of the answer. <a href="#/">See the matching cards on the Action board.</a></div></div>`;
    if (sel) drill(sel, false);
  };
  const drill = (cat, scroll = true) => {
    sel = cat;
    $$('.vcat').forEach((b) => b.classList.toggle('sel', b.dataset.c === cat));
    const c = data.categories.find((x) => x.category === cat);
    const rows = data.rows.filter((r) => r.question_category === cat);
    const slug = String(cat).toLowerCase().replace(/_/g, '-');
    const snaps = data.snapshots.filter((s) => s.filename.toLowerCase().includes(slug) || slug.split('-').some((w) => w.length > 5 && s.filename.toLowerCase().includes(w)));
    const first = c.by_date[0], last = c.by_date[c.by_date.length - 1];
    const change = c.by_date.length > 1 && pct(last.arcadia, last.probes) !== pct(first.arcadia, first.probes)
      ? `Between ${fmtDay(first.date)} and ${fmtDay(last.date)}, the share of probes citing Arcadia in this category moved from ${pct(first.arcadia, first.probes)}% to ${pct(last.arcadia, last.probes)}%.` : '';
    $('#drill').innerHTML = `<div class="card"><div class="card-h"><div><h2>${esc(nice(cat))}: every probe</h2><div class="sub">${esc(change) || 'Each row is one assistant answering one buying question on one date.'}</div></div></div>
      <div class="card-b" style="padding-top:8px"><div class="tablewrap" style="max-height:none"><table class="t"><thead><tr><th>Date</th><th>Buying question</th><th>Assistant</th><th>Cited</th><th>Source domain</th><th style="text-align:right">Position</th></tr></thead><tbody>${rows.map((r) => `<tr><td class="small" style="white-space:nowrap">${esc(fmtDay(String(r.probe_date).slice(0, 10)))}</td><td class="small">${esc(r.buying_question)}</td><td class="small">${esc(r.llm_name)}</td><td>${yes(r.arcadia_cited) ? '<span class="chip green">Arcadia</span>' : ''}${yes(r.corvexa_cited) ? ' <span class="chip red">Corvexa</span>' : ''}${!yes(r.arcadia_cited) && !yes(r.corvexa_cited) ? '<span class="chip">Neither</span>' : ''}</td><td class="small mono">${esc(r.cited_domain || '-')}</td><td class="small" style="text-align:right">${esc(r.mention_order ?? '-')}</td></tr>`).join('')}</tbody></table></div>
      ${snaps.length ? `<div class="xs muted lbl2" style="margin-top:14px">Answer snapshots for this category (open to read the answer the citation came from)</div><div class="evs">${snaps.map((s, i) => `<button class="evchip doc" data-snap="${i}">&#9776; ${esc(s.label)}</button>`).join('')}</div>` : ''}
      ${data.content.length ? `<div class="xs muted lbl2" style="margin-top:14px">Content that can be cited</div><div class="evs">${data.content.map((s, i) => `<button class="evchip doc" data-cont="${i}" title="${esc(s.content_url || '')}">&#9776; ${esc(s.label)}${s.last_updated ? ' - updated ' + esc(String(s.last_updated).slice(0, 10)) : ''}</button>`).join('')}</div>` : ''}</div></div>`;
    if (scroll) $('#drill').scrollIntoView({ behavior: 'smooth', block: 'start' });
    $$('#drill [data-snap]').forEach((b) => b.addEventListener('click', () => { const s = snaps[+b.dataset.snap]; openEvidence({ kind: 'doc', filename: s.filename, label: s.label }, ''); }));
    $$('#drill [data-cont]').forEach((b) => b.addEventListener('click', () => { const s = data.content[+b.dataset.cont]; openEvidence({ kind: 'doc', filename: s.filename, label: s.label }, ''); }));
  };
  const load = async () => {
    try { data = await api('/api/visibility', { timeout: 60000 }); draw(); }
    catch (e) { $('#body').innerHTML = failure(e); $('#retry')?.addEventListener('click', () => { $('#body').innerHTML = loading(3, 200); load(); }); }
  };
  $('#body').addEventListener('click', (e) => { const b = e.target.closest('.vcat'); if (b) drill(b.dataset.c); });
  $('#body').addEventListener('keydown', (e) => { const b = e.target.closest('.vcat'); if (b && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); drill(b.dataset.c); } });
  await load();
}
