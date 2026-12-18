import { api, setCleaner } from './lib.js';

let byStem = new Map();
let ready = null;
const stemOf = (s) => String(s).replace(/\.txt$/i, '').toLowerCase();
const TOKEN = /\[?(?:document:\s*)?\b((?:DEMO|LOSS|REF|SF|EVT|SNAP|WEB|DOC)-[A-Za-z0-9_\-]*[A-Za-z0-9](?:\.txt)?)\]?/g;

export const labelFor = (name) => {
  const k = stemOf(name);
  const hit = byStem.get(k) || [...byStem.entries()].find(([s]) => s.startsWith(k))?.[1];
  return hit ? hit.label : String(name).replace(/\.txt$/i, '').replace(/[_\-]+/g, ' ');
};
export const recFor = (name) => byStem.get(stemOf(name));

const KEEP = new Set(['LLC', 'LP', 'LLP', 'LTD', 'USA', 'US', 'AG', 'PLC', 'II', 'III', 'IV', 'AUD', 'SQL', 'GA', 'ROI', 'QBR', 'CMP', 'AI', 'LLM']);
const smartCase = (n) => n.toLowerCase().split(/(\s+)/).map((w) => { const u = w.toUpperCase().replace(/[,.]$/, ''); if (KEEP.has(u)) return w.toUpperCase(); if (/^(of|and|the|for|to|a|an)$/.test(w)) return w; if (/^inc\.?,?$/i.test(w)) return w.charAt(0).toUpperCase() + w.slice(1); return w.replace(/(^|[(\/\-])([a-z])/g, (_, a, b) => a + b.toUpperCase()); }).join('');
const CAPS_RE = /(?<![A-Za-z0-9\-_])[A-Z][A-Z&'.]+(?:,?[ \t]+[A-Z][A-Z&'.]+){2,}(?![a-z0-9\-_])[,.]?/g;
const DOUBLE_RE = /\b([A-Z][\w'&]*(?: [A-Z][\w'&]*){0,6}) (?:(?:from|of|in|under|to|with|per|and|between) |\()\1 \(/g;

const UUID_RE = /(?:\b(?:the\s+)?(?:document|file|record|resource|source)s?\s+)?`?\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(?:\.json)?`?/gi;

export function clean(text) {
  let s = String(text || '').replace(/\(?\/?projects\/[^\s)\]]+\)?/g, '').replace(TOKEN, (_, tok) => labelFor(tok));
  s = s.replace(UUID_RE, (m) => { const id = (m.match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i) || [''])[0]; const r = recFor(id + '.json'); return r && r.label && !/^Structured record$/.test(r.label) ? r.label : 'a structured record'; });
  s = s.replace(/`([a-z][a-z0-9]*(?:_[a-z0-9]+)+)\s*[:=]\s*(true|false)`/gi, (_, w, v) => `${w.replace(/_/g, ' ')}: ${/^true$/i.test(v) ? 'yes' : 'no'}`);
  s = s.replace(/`([a-z][a-z0-9]*(?:_[a-z0-9]+)+)`/g, (_, w) => w.replace(/_/g, ' '));
  s = s.replace(/\b[Aa]ssistant[_ ]([abAB])\b/g, (_, l) => `Assistant ${l.toUpperCase()}`);
  s = s.replace(/\b(cited|mentioned|recommended) (was|is|were) (True|False)\b/g, (_, a, b, v) => `${a} ${b} ${v.toLowerCase()}`);
  s = s.replace(/\b(ratio of )(\d+\.\d{2,})(?!\d|x)/g, (_, a, n) => `${a}${(+n).toFixed(1)}x`);
  s = s.replace(DOUBLE_RE, '$1 (');
  s = s.replace(CAPS_RE, (run) => (/[a-z]/.test(run) || /^(?:\b[A-Z]{1,2}\b[.,]?\s*)+$/.test(run) || /^(?:[A-Z]{2,5}\s+)*(?:AUD|SQL)/.test(run) ? run : smartCase(run.replace(/[,.]$/, '')) + (/[,.]$/.test(run) ? run.slice(-1) : '')));
  s = s.replace(/\b[a-z]+(?:_[a-z]+)+\b/g, (w) => w.replace(/_/g, ' '));
  return s;
}

export function labelsReady() {
  if (!ready) {
    ready = api('/api/catalogue', { timeout: 40000 }).then((rows) => {
      byStem = new Map(rows.map((r) => [stemOf(r.filename), r]));
      setCleaner(clean);
    }).catch(() => { ready = null; });
  }
  return ready;
}
