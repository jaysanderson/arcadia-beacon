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

export function clean(text) {
  let s = String(text || '').replace(TOKEN, (_, tok) => labelFor(tok));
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
