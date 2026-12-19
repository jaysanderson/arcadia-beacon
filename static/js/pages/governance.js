import { $, api, esc, failure, loading, fmtTime, trunc } from '../lib.js';

function groupEvents(evs) {
  const out = [];
  for (const e of evs) {
    const last = out[out.length - 1];
    if (last && last.action === e.action && last.who.label === e.who.label && !e.detail && !last.detail) last.n += 1;
    else out.push({ ...e, n: 1 });
  }
  return out;
}

export async function render(root) {
  root.innerHTML = `<div class="page-head"><div><div class="eyebrow">Admin</div><h1>Governance</h1><p>Who did what, when, and which models are allowed to run. All of it is read live from the platform's own audit trail.</p></div><button class="btn sm" id="rf">Refresh</button></div><div id="body">${loading(3, 90)}</div>`;
  const load = async () => {
    try {
      const d = await api('/api/governance', { timeout: 45000 });
      $('#body').innerHTML = `<div class="grid g-main"><div class="card"><div class="card-h"><div><h3>Activity stream</h3><div class="sub">${d.events.length} most recent events, repeats grouped on this project. This is a shared sandbox, so activity from every visitor appears here</div></div></div><div class="card-b"><div class="feed">${groupEvents(d.events).map((e) => `<div class="fe"><time>${esc(fmtTime(e.at))}</time><div><b>${esc(e.action)}${e.n > 1 ? ` (${e.n} times)` : ''}</b><div class="who">${esc(e.who.label)} - ${esc(e.who.kind)}</div>${e.detail ? `<q>${esc(trunc(e.detail, 180))}</q>` : ''}</div></div>`).join('') || '<div class="state"><h3>No activity yet</h3></div>'}</div></div></div>
      <div class="stack" style="align-self:start"><div class="card"><div class="card-h"><div><h3>Access</h3><div class="sub">Principals with access to this project</div></div></div><div class="card-b" style="padding-top:8px">${d.principals.map((p) => `<div class="row" style="justify-content:space-between;padding:9px 0;border-bottom:1px solid var(--line-2)"><div><b class="small">${esc(p.label)}</b><div class="xs muted">${esc(p.kind)}</div></div><span class="chip blue">${esc(p.role)}</span></div>`).join('')}<p class="xs muted" style="margin:12px 0 0">The Beacon server holds the only key. The browser never sees it.</p></div></div>
      <div class="card"><div class="card-h"><div><h3>Model controls</h3><div class="sub">Every platform agent is pinned to one cheap model</div></div></div><div class="card-b" style="padding-top:8px">${d.pins.length ? d.pins.map((p) => `<div class="row" style="justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--line-2)"><span class="small">${esc(p.agent.replace(/_/g, ' '))}</span><span class="chip ${p.model_id === d.pin ? 'green' : ''}">${esc(p.model_id || 'platform default')}</span></div>`).join('') : '<div class="small muted">Model settings could not be read.</div>'}<p class="legend">Green is this app's pinned cheap model. Grey is a different small model the platform assigns to its ontology and schema helpers; this app never calls those helpers. Every pin is shown as the platform reports it.</p></div></div><div class="card"><div class="card-h"><div><h3>Metering counters</h3><div class="sub">This app caps every gesture that calls a model</div></div></div><div class="card-b" style="padding-top:8px">${d.meter.map((m) => `<div class="row" style="justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--line-2)"><span class="small">${esc(m.what)}</span><span class="chip">${m.used} of ${m.limit} per ${esc(m.window)}</span></div>`).join('')}</div></div><div class="card"><div class="card-h"><div><h3>BI feeds</h3><div class="sub">What Beacon exposes to a BI tool such as Domo</div></div></div><div class="card-b small" style="padding-top:8px;line-height:1.6"><div class="row" style="justify-content:space-between"><span>Pull feeds</span><span class="chip ${d.feeds.feeds_enabled ? 'green' : ''}">${d.feeds.feeds_enabled ? 'Enabled, token required' : 'Not enabled'}</span></div><div class="row" style="justify-content:space-between;margin-top:6px"><span>Domo push</span><span class="chip ${d.feeds.configured ? 'green' : ''}">${d.feeds.configured ? 'Configured' + (d.feeds.signed ? ', signed' : '') : 'Not configured'}</span></div>${d.feeds.configured ? `<div class="xs muted" style="margin-top:6px">${d.feeds.last_push_at ? `Last push ${esc(d.feeds.last_push_at)}: ${d.feeds.last_push_rows} rows${d.feeds.last_error ? ', last error: ' + esc(d.feeds.last_error) : ''}.` : 'Nothing has been pushed yet. A push fires when an insight run started in Beacon completes.'}</div>` : '<div class="xs muted" style="margin-top:6px">Nothing is sent anywhere until a webhook address is configured.</div>'}<p class="legend">Feeds use their own revocable credential. The platform key never leaves the Beacon server.</p></div></div></div></div>`;
    } catch (e) { $('#body').innerHTML = failure(e); $('#retry')?.addEventListener('click', load); }
  };
  $('#rf').addEventListener('click', () => { $('#body').innerHTML = loading(3, 90); load(); });
  await load();
}
