// Shared helpers: escaping, fetch with timeout and honest failure states, SSE reader, tiny markdown.

export const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
export const $ = (sel, root = document) => root.querySelector(sel);
export const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; }
}

export async function api(path, { method = 'GET', body, timeout = 30000, signal } = {}) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort('timeout'), timeout);
  if (signal) signal.addEventListener('abort', () => ctl.abort('cancel'));
  try {
    const opt = { method, signal: ctl.signal, headers: {} };
    if (body instanceof FormData) opt.body = body;
    else if (body !== undefined) { opt.body = JSON.stringify(body); opt.headers['Content-Type'] = 'application/json'; }
    const r = await fetch(path, opt);
    const text = await r.text();
    let data = null;
    try { data = text ? JSON.parse(text) : null; } catch { data = { raw: text }; }
    if (!r.ok) throw new ApiError((data && (data.error || data.detail)) || `Request failed (${r.status})`, r.status);
    return data;
  } catch (e) {
    if (e instanceof ApiError) throw e;
    if (ctl.signal.aborted && ctl.signal.reason === 'timeout') throw new ApiError(`No answer after ${Math.round(timeout / 1000)} seconds. The platform may be busy.`, 504);
    if (ctl.signal.aborted) throw new ApiError('Cancelled', 0);
    throw new ApiError('Could not reach the Beacon server. Check your connection and retry.', 0);
  } finally { clearTimeout(timer); }
}

// Reads an SSE response; calls onEvent for each parsed data object. Resolves when the stream ends.
export async function stream(path, { body, method = 'POST', timeout = 120000, stall = 45000, onEvent, signal }) {
  const ctl = new AbortController();
  if (signal) signal.addEventListener('abort', () => ctl.abort('cancel'));
  let timer;
  const arm = (ms) => { clearTimeout(timer); timer = setTimeout(() => ctl.abort('timeout'), ms); };
  arm(timeout);
  try {
    const r = await fetch(path, { method, signal: ctl.signal, headers: body !== undefined ? { 'Content-Type': 'application/json' } : {}, body: body !== undefined ? JSON.stringify(body) : undefined });
    if (!r.ok) {
      let d = null; try { d = await r.json(); } catch {}
      throw new ApiError((d && (d.error || d.detail)) || `Request failed (${r.status})`, r.status);
    }
    const reader = r.body.getReader();
    const dec = new TextDecoder();
    let buf = '';
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      arm(stall);
      buf += dec.decode(value, { stream: true });
      let i;
      while ((i = buf.indexOf('\n\n')) >= 0) {
        const chunk = buf.slice(0, i); buf = buf.slice(i + 2);
        for (const line of chunk.split('\n')) {
          if (!line.startsWith('data:')) continue;
          try { onEvent(JSON.parse(line.slice(5))); } catch (err) { if (err instanceof SyntaxError) continue; throw err; }
        }
      }
    }
  } catch (e) {
    if (e instanceof ApiError) throw e;
    if (ctl.signal.aborted && ctl.signal.reason === 'timeout') throw new ApiError('The stream stalled and was stopped. You can retry.', 504);
    if (ctl.signal.aborted) throw new ApiError('Stopped', 0);
    throw new ApiError('The connection dropped. You can retry.', 0);
  } finally { clearTimeout(timer); }
}

export function toast(msg, bad = false) {
  const t = document.createElement('div');
  t.className = 'toast' + (bad ? ' bad' : '');
  t.textContent = msg;
  $('#toasts').append(t);
  setTimeout(() => t.remove(), 4200);
}

export const loading = (rows = 3, h = 56) => `<div class="stack" aria-busy="true">${Array.from({ length: rows }, () => `<div class="skel" style="height:${h}px"></div>`).join('')}</div>`;

export function failure(err, retryId = 'retry') {
  const msg = err instanceof Error ? err.message : String(err);
  return `<div class="state err" role="alert"><h3>That did not load</h3><div>${esc(msg)}</div><button class="btn sm" id="${retryId}">Retry</button></div>`;
}

export const ICONS = {
  home: '<path d="M3 11l9-8 9 8v10a1 1 0 01-1 1h-5v-7H9v7H4a1 1 0 01-1-1z"/>',
  docs: '<path d="M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h6"/>',
  ask: '<path d="M21 15a2 2 0 01-2 2H8l-5 4V5a2 2 0 012-2h14a2 2 0 012 2z"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
  graph: '<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="8" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M8.3 6.6l7.4 1M7.4 8.2l3.4 7.7M16.7 10.3l-3.4 5.7"/>',
  agent: '<rect x="4" y="8" width="16" height="11" rx="3"/><path d="M12 8V5"/><circle cx="12" cy="4" r="1"/><circle cx="9" cy="13" r="1"/><circle cx="15" cy="13" r="1"/><path d="M9 17h6"/>',
  pen: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5M4 20h16"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
  eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
  gap: '<path d="M3 5h7v14H3zM14 5h7v14h-7z"/><path d="M10 12h4"/>',
  signal: '<path d="M4 12a8 8 0 018-8M4 12a8 8 0 008 8M8 12a4 4 0 014-4M8 12a4 4 0 004 4"/><circle cx="12" cy="12" r="1.2"/>',
  thread: '<circle cx="5" cy="12" r="2.2"/><circle cx="12" cy="6" r="2.2"/><circle cx="12" cy="18" r="2.2"/><circle cx="19" cy="12" r="2.2"/><path d="M7 11l3-3.5M7 13l3 3.5M14 7.5l3 3M14 16.5l3-3"/>',
  shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
};
export const icon = (n, s = 18) => `<svg viewBox="0 0 24 24" width="${s}" height="${s}" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[n] || ''}</svg>`;

export const fmtTime = (iso) => {
  if (!iso) return '';
  const d = new Date(iso.endsWith('Z') ? iso : iso + 'Z');
  return d.toLocaleString('en-AU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'UTC' }) + ' UTC';
};
export const fmtSecs = (ms) => (ms / 1000).toFixed(ms < 10000 ? 1 : 0) + ' s';

// Minimal, safe markdown: headings, bold, italics, code, bullets, paragraphs. Escapes first.
// Citation tokens like [resource-<32 hex>] become numbered superscripts via opts.cite(rid) -> {n, href, title}.
let cleaner = null;
export const setCleaner = (fn) => { cleaner = fn; };
export function md(src, opts = {}) {
  const lines = (opts.raw || !cleaner ? String(src || '') : cleaner(src)).toString().replace(/\(?\/?projects\/[^\s)\]]+\)?/g, '').replace(/\r\n?/g, '\n').split('\n');
  const out = []; let list = false; let para = [];
  const inline = (t) => {
    let s = esc(t);
    s = s.replace(/`([^`]+)`/g, '<code>$1</code>').replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/(^|[^*])\*([^*\s][^*]*)\*/g, '$1<i>$2</i>');
    s = s.replace(/\[([^\]\[]+)\]\((#\/[A-Za-z0-9\/_\-?=&.%]+)\)/g, '<a href="$2">$1</a>');
    s = s.replace(/\u27e6([\d,]+)\u27e7/g, (_, ns) => ns.split(',').map((n) => `<sup class="cite" data-n="${n}" title="Source ${n}">${n}</sup>`).join(''));
    s = s.replace(/\[\[(\d+)\]\(#reference-\d+\)\]/g, (_, n) => `<sup class="cite" data-ref="${n}" title="Reference ${n}">${n}</sup>`);
    if (opts.cite) {
      s = s.replace(/\[resource-[^\]]*$/, '');
      if (opts.resolve) s = s.replace(/\[source:\s*([^\]]*?)(?:,\s*chunk_id:\s*(\d+))?\]/g, (_, label, ch) => {
        const rid = opts.resolve(label); if (!rid) return '';
        const c = opts.cite(rid);
        return c ? `<sup class="cite" data-rid="${rid}"${ch ? ` data-chunk="${ch}"` : ''} title="${esc(c.title)}${ch ? ` - clause ${ch}` : ''}">${c.n}</sup>` : '';
      });
      s = s.replace(/\[(resource-[0-9a-f]{32}[^\]]*)\]/g, (_, body) => {
        const seen = new Set();
        return body.split(/\s*;\s*/).map((seg) => {
          const m = seg.match(/resource-([0-9a-f]{32})(?:[^]*?chunk_id:\s*(\d+))?/);
          if (!m) return '';
          const rid = `resource-${m[1]}`, key = rid;
          if (seen.has(key)) return '';
          seen.add(key);
          const c = opts.cite(rid);
          return c ? `<sup class="cite" data-rid="${rid}"${m[2] ? ` data-chunk="${m[2]}"` : ''} title="${esc(c.title)}${m[2] ? ` - clause ${m[2]}` : ''}">${c.n}</sup>` : '';
        }).join('');
      });
    }
    return s;
  };
  const flush = () => { if (para.length) { out.push(`<p>${inline(para.join(' '))}</p>`); para = []; } };
  const closeList = () => { if (list) { out.push('</ul>'); list = false; } };
  for (const raw of lines) {
    const l = raw.trimEnd();
    if (/^:::/.test(l)) continue;
    let m;
    if (!l.trim()) { flush(); closeList(); continue; }
    if ((m = l.match(/^(#{1,4})\s+(.*)$/))) { flush(); closeList(); const n = Math.min(m[1].length + (opts.shift || 0), 4); out.push(`<h${n}>${inline(m[2])}</h${n}>`); continue; }
    if ((m = l.match(/^\s*[*\-]\s+(.*)$/))) { flush(); if (!list) { out.push('<ul>'); list = true; } out.push(`<li>${inline(m[1])}</li>`); continue; }
    closeList(); para.push(l.trim());
  }
  flush(); closeList();
  return out.join('\n');
}

const FIELD = { value_aud: 'Value (AUD)', spend_aud: 'Spend (AUD)', opp_id: 'Opportunity', campaign_id: 'Campaign', source_campaign_id: 'Sourced by', last_touch_campaign_id: 'Last touch', expected_close: 'Expected close', created_date: 'Created', arcadia_cited: 'Arcadia cited', corvexa_cited: 'Corvexa cited', cited_domain: 'Cited domain', llm_name: 'Assistant', question_category: 'Question category', probe_date: 'Probe date', mention_order: 'Mention order' };
const fieldLabel = (k) => FIELD[k] || (k.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase()));
// Structured-row sources arrive as "key : value key : value". Show them as a small labelled card, never as the raw dump.
export function factsCard(text) {
  const t = String(text || '');
  const parts = t.split(/(?:^|\s)([a-z][a-z0-9_]{2,}) : /).slice(1);
  if (parts.length < 6) return null;
  const rows = [];
  for (let i = 0; i < parts.length; i += 2) rows.push([parts[i], (parts[i + 1] || '').trim()]);
  return `<dl class="kv">${rows.filter(([, v]) => v && v !== 'None' && v !== 'null').map(([k, v]) => `<div><dt>${esc(fieldLabel(k))}</dt><dd>${esc(/^[a-z0-9]+(?:_[a-z0-9]+)+$/.test(v) ? v.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase()).replace(/^(Assistant) ([ab])$/, (_, a, l) => `${a} ${l.toUpperCase()}`) : v)}</dd></div>`).join('')}</dl>`;
}

export const trunc = (s, n) => (s && s.length > n ? s.slice(0, n - 1).trimEnd() + '...' : s || '');
export const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
