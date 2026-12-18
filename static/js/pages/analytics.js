import { $, $$, api, esc, failure, loading, trunc } from '../lib.js';
import { money, moneyShort } from '../data.js';
import { labelsReady } from '../labels.js';
import { renderChart } from '../charts.js';
import { wireEvidence } from '../evidence.js';

const num = (v) => Number(v) || 0;

export async function render(root) {
  await labelsReady();
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Insight</div><h1>Analytics</h1>
    <p>The supporting numbers behind the action board: campaign spend against the pipeline it sourced, web analytics, and live charts. Every figure is read with SQL from the structured data the platform holds.</p></div><div class="row"><span class="chip brass live" id="fresh">Reading live data</span><button class="btn sm" id="refresh">Refresh</button></div></div>
    <div id="body">${loading(3, 200)}</div>`;
  let ev = {};
  const load = async () => {
    $('#fresh').textContent = 'Reading live data';
    const t0 = performance.now();
    try {
      const [p, charts] = await Promise.all([api('/api/pipeline', { timeout: 60000 }), api('/api/charts', { timeout: 60000 })]);
      paint(p, charts);
      $('#fresh').textContent = `Live from SQL in ${((performance.now() - t0) / 1000).toFixed(1)} s`;
    } catch (e) { $('#body').innerHTML = failure(e); $('#fresh').textContent = 'Failed'; $('#retry')?.addEventListener('click', load); }
  };

  function paint(p, charts) {
    const camps = p.campaigns.slice().sort((a, b) => (b.ratio || 0) - (a.ratio || 0));
    const maxPl = Math.max(...camps.map((c) => num(c.pipeline_aud)), 1);
    const byPage = {};
    for (const r of p.analytics) { const k = r.landing_page; const e = byPage[k] || { page: k, sessions: 0, conv: 0, weeks: [] }; e.sessions += num(r.sessions); e.conv += num(r.conversions); e.weeks.push({ w: String(r.week_start).slice(0, 10), s: num(r.sessions), c: num(r.conversions) }); byPage[k] = e; }
    const pages = Object.values(byPage).sort((a, b) => b.sessions - a.sessions);
    ev = {};
    const evCamps = camps.filter((c) => /event|webinar|field/i.test(`${c.campaign_type} ${c.channel} ${c.campaign_name}`));
    $('#body').innerHTML = `
      <div class="grid g-main"><div class="card"><div class="card-h"><div><h2>Campaign spend against pipeline sourced</h2><div class="sub">One SQL join of the campaigns table to the opportunities table. Ranked by pipeline per dollar spent.</div></div></div>
        <div class="card-b" style="padding-top:8px"><table class="t"><thead><tr><th>Campaign</th><th style="text-align:right">Spend</th><th style="text-align:right">Opps</th><th>Pipeline sourced</th><th style="text-align:right">Per $1</th></tr></thead><tbody>${camps.map((c) => `<tr><td><div class="title">${esc(c.campaign_name)}</div><div class="sub">${esc(c.campaign_id)} - ${esc(c.campaign_type || '')}${c.channel ? ', ' + esc(c.channel) : ''}</div></td><td style="text-align:right">${money(c.spend_aud)}</td><td style="text-align:right">${num(c.opps)}</td><td style="min-width:150px"><div class="hbar" style="grid-template-columns:1fr 78px"><span class="tr"><i style="width:${(num(c.pipeline_aud) / maxPl) * 100}%"></i></span><span class="n" style="text-align:right;font-weight:700">${money(c.pipeline_aud)}</span></div></td><td style="text-align:right;font-weight:700;color:${c.ratio >= 5 ? 'var(--green)' : c.ratio === 0 || c.ratio == null ? 'var(--red)' : 'var(--ink)'}">${c.ratio == null ? '-' : c.ratio + 'x'}</td></tr>`).join('')}</tbody></table></div></div>
        <div class="stack" style="align-self:start"><div class="card"><div class="card-h"><div><h3>Event return on spend</h3><div class="sub">Events with a campaign record</div></div></div><div class="card-b" id="evt"></div></div></div></div>
      ${charts.length ? `<div class="grid g2" id="charts" style="margin-top:18px">${charts.map((c) => `<div class="card"><div class="card-h"><div><h2>${esc(c.title)}</h2><div class="sub">Live visualisation, SQL re-run on every load</div></div></div><div class="card-b">${renderChart(c)}</div></div>`).join('')}</div>` : ''}
      <div class="card" style="margin-top:18px"><div class="card-h"><div><h2>Web analytics by landing page</h2><div class="sub">GA4-style export. Sessions and conversions per week; the conversion rate is what to watch, not traffic.</div></div></div>
        <div class="card-b" style="padding-top:8px"><div class="tablewrap" style="max-height:none"><table class="t"><thead><tr><th>Landing page</th><th style="text-align:right">Sessions</th><th style="text-align:right">Conversions</th><th>Weekly sessions to conversions</th></tr></thead><tbody>${pages.map((g) => `<tr><td class="mono" style="font-size:12.5px">${esc(g.page)}</td><td style="text-align:right">${g.sessions.toLocaleString('en-AU')}</td><td style="text-align:right">${g.conv}</td><td class="small">${g.weeks.map((w) => `<span style="white-space:nowrap">${w.s.toLocaleString('en-AU')} &rarr; <b>${w.c}</b></span>`).join('<span class="faint"> | </span>')}</td></tr>`).join('') || '<tr><td colspan="4" class="muted">No analytics rows.</td></tr>'}</tbody></table></div></div></div>`;
    const evBox = $('#evt');
    const summaries = p.events.summaries.map((s, i) => { ev[`s${i}`] = { kind: 'doc', filename: s.filename, label: s.label }; return `<button class="evchip doc" data-ev="s${i}">&#9776; ${esc(trunc(s.label, 52)).replace(/ \((\d+) (\w+)\)$/, "\u00a0($1\u00a0$2)")}</button>`; }).join('');
    evBox.innerHTML = `${evCamps.map((c) => `<div class="row" style="justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--line-2)"><span class="small"><b>${esc(c.campaign_name)}</b><br><span class="muted">${money(c.spend_aud)} spend, ${money(c.pipeline_aud)} pipeline</span></span><span class="v2">${c.ratio == null ? '-' : c.ratio + 'x'}</span></div>`).join('') || '<div class="small muted">No event campaigns in the campaign table.</div>'}
      <div class="xs muted lbl2" style="margin-top:14px">Event summaries</div><div class="evs">${summaries || '<span class="small muted">None loaded.</span>'}</div>
      ${p.events.loaded ? '' : '<div class="marker" style="margin-top:14px"><div><b>Drill-down lands with the next data phase.</b> The row-level view of spend, attendance, leads and the opportunity each lead became arrives with the next load of the events data. The summaries and the campaign-to-pipeline figures above are live now.</div></div>'}`;
  }
  wireEvidence($('#body'), (id) => ev[id]);
  $('#refresh').addEventListener('click', load);
  await load();
}
