import { esc, trunc } from './lib.js';
import { moneyShort } from './data.js';

const PALETTE = ['#5b4cf0', '#0ea5e9', '#f97316', '#10b981', '#ec4899', '#a78bfa', '#f59e0b', '#94a3b8'];
const SEM = { 'auto-renews': '#f97316', 'fixed term': '#5b4cf0', uncapped: '#e5484d', capped: '#10b981', met: '#10b981', open: '#5b4cf0', overdue: '#e5484d', won: '#10b981', 'closed won': '#10b981', lost: '#e5484d', 'closed lost': '#e5484d', stalled: '#f97316' };
const colorFor = (label, i) => SEM[String(label).toLowerCase()] || PALETTE[i % PALETTE.length];
const titleCase = (s) => (s === String(s).toLowerCase() || s !== String(s).toUpperCase()) ? String(s) : String(s).toLowerCase().replace(/\b([a-z])/g, (m) => m.toUpperCase()).replace(/\b(And|Of|The|To)\b/g, (m) => m.toLowerCase());

function mergeCase(values, cat, num) {
  const m = new Map();
  for (const v of values) { const k = String(v[cat]).toLowerCase(); const e = m.get(k) || { label: titleCase(v[cat]), n: 0 }; e.n += Number(v[num]) || 0; m.set(k, e); }
  return [...m.values()].sort((a, b) => b.n - a.n);
}

export function renderChart(c) {
  if (c.error) return `<div class="state err"><h3>Chart unavailable</h3><div>${esc(c.error)}</div></div>`;
  const v = c.values || [];
  if (!v.length) return '<div class="state"><h3>No data yet</h3></div>';
  const grouped = (cats, series, val, colour, fmt, note) => {
    const max = Math.max(...cats.flatMap((k) => series.map((n) => val(k, n))), 1);
    return `<div class="gbars" role="img" aria-label="${esc(c.title)}">${cats.map((k) => `<div class="gb"><div class="gbars-bars">${series.map((n, i) => `<div class="gbar"><b>${val(k, n)}</b><i style="height:${Math.max(2, (val(k, n) / max) * 96)}px;background:${colour(n, i)}"></i></div>`).join('')}</div><span>${esc(fmt(k))}</span></div>`).join('')}</div><div class="legend lrow">${series.map((n, i) => `<div><span class="sw" style="background:${colour(n, i)}"></span>${esc(n)}</div>`).join('')}</div><div class="xs muted" style="text-align:center;margin-top:6px">${esc(note)}</div>`;
  };
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  if (c.mark === 'bar' && c.color === 'vendor' && v[0] && 'question_category' in v[0]) {
    const cats = [...new Set(v.map((r) => r.question_category))];
    const vendors = [...new Set(v.map((r) => r.vendor))];
    return grouped(cats, vendors, (k, n) => v.filter((r) => r.question_category === k && r.vendor === n).reduce((a, r) => a + (Number(r.citations) || 0), 0),
      (n) => (/corvexa/i.test(n) ? '#f97316' : '#5b4cf0'), (k) => String(k).replace(/_/g, ' ').replace(/^./, (m) => m.toUpperCase()), 'Citations across all probes in each buying-question category');
  }
  if (c.mark === 'line' && c.color === 'landing_page' && v[0] && 'week_start' in v[0]) {
    const weeks = [...new Set(v.map((r) => String(r.week_start).slice(0, 10)))].sort();
    const pages = [...new Set(v.map((r) => r.landing_page))];
    return grouped(weeks, pages, (k, n) => v.filter((r) => String(r.week_start).slice(0, 10) === k && r.landing_page === n).reduce((a, r) => a + (Number(r.conversions) || 0), 0),
      (n, i) => ['#5b4cf0', '#0ea5e9', '#f97316', '#10b981'][i % 4], (k) => `${+k.slice(8, 10)} ${MON[+k.slice(5, 7) - 1]}`, 'Conversions per week, oldest to newest');
  }
  if (c.mark === 'arc') {
    const rows = mergeCase(v, c.color, c.theta);
    const tot = rows.reduce((s, r) => s + r.n, 0) || 1;
    let acc = 0; const R = 54, C = 2 * Math.PI * R;
    const segs = rows.map((r, i) => { const len = (r.n / tot) * C; const s = `<circle r="${R}" cx="70" cy="70" fill="none" stroke="${colorFor(r.label, i)}" stroke-width="22" stroke-dasharray="${len} ${C - len}" stroke-dashoffset="${-acc}" transform="rotate(-90 70 70)"/>`; acc += len; return s; }).join('');
    return `<div class="donut-wrap"><svg viewBox="0 0 140 140" width="150" height="150" role="img" aria-label="${esc(c.title)}">${segs}<text x="70" y="68" text-anchor="middle" style="font:700 28px ui-sans-serif,system-ui,sans-serif;fill:#101828">${tot}</text><text x="70" y="86" text-anchor="middle" style="font:11px system-ui;fill:#667085">total</text></svg><div class="legend">${rows.map((r, i) => `<div><span class="sw" style="background:${colorFor(r.label, i)}"></span>${esc(r.label)}<b>${r.n}</b></div>`).join('')}</div></div>`;
  }
  if (c.mark === 'bar' && c.y && v[0] && typeof v[0][c.y] === 'string') {
    const rows = mergeCase(v, c.y, c.x); const max = Math.max(...rows.map((r) => r.n), 1);
    return `<div class="chart">${rows.map((r) => `<div class="hbar" title="${esc(r.label)}"><span class="nm">${esc(trunc(r.label.replace(/ Agreement$/, ''), 34))}</span><span class="tr"><i style="width:${(r.n / max) * 100}%"></i></span><span class="n">${r.n}</span></div>`).join('')}</div>`;
  }
  const rows0 = mergeCase(v, c.x, c.y);
  if (rows0.length > 5 && !rows0.every((r) => /^\d{4}-\d{2}$/.test(r.label))) {
    const mx = Math.max(...rows0.map((r) => r.n), 1);
    const fmt = (n) => (/aud|pipeline|spend|value/i.test(c.y) ? (n >= 1e6 ? '$' + (Math.round(n / 1e4) / 100).toFixed(2) + 'M' : n >= 1e3 ? '$' + Math.round(n / 1e3).toLocaleString('en-AU') + 'k' : '$' + n) : n.toLocaleString('en-AU'));
    return `<div class="chart">${rows0.map((r) => `<div class="hbar" title="${esc(r.label)}: ${esc(fmt(r.n))}"><span class="nm">${esc(trunc(r.label, 30))}</span><span class="tr"><i style="width:${(r.n / mx) * 100}%"></i></span><span class="n">${esc(fmt(r.n))}</span></div>`).join('')}</div>`;
  }
  const rows = rows0; if (rows.every((r) => /^\d{4}-\d{2}$/.test(r.label))) rows.sort((a, b) => a.label.localeCompare(b.label)); const max = Math.max(...rows.map((r) => r.n), 1);
  return `<div class="vbars">${rows.map((r, i) => `<div class="c"><b>${/aud|pipeline|spend|value/i.test(`${c.y} ${c.title}`) ? moneyShort(r.n) : (r.n >= 1000 ? (r.n / 1000).toLocaleString('en-AU') + 'k' : r.n)}</b><i style="height:${(r.n / max) * 100}px;background:${colorFor(r.label, i)}"></i><span>${/^\d{4}-\d{2}$/.test(r.label) ? ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+r.label.slice(5) - 1] + '<br>' + r.label.slice(2, 4) : esc(r.label)}</span></div>`).join('')}</div>`;
}
