export const money = (n) => (n == null || Number.isNaN(+n) ? '-' : '$' + Math.round(+n).toLocaleString('en-AU'));
export const moneyShort = (n) => { n = +n || 0; return n >= 1e6 ? '$' + (Math.round(n / 1e4) / 100).toFixed(n % 1e6 ? 2 : 0) + 'M' : n >= 1e3 ? '$' + Math.round(n / 1e3) + 'k' : '$' + Math.round(n); };
export const fmtDay = (d) => { if (!d) return ''; const x = new Date(d + 'T00:00:00Z'); return x.toLocaleDateString('en-AU', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' }); };
export const KIND_CLS = { demo: 'blue', loss: 'red', reference: 'green', scout: 'amber', event: 'brass', web: '', enablement: '', snapshot: 'blue' };
export const human = (s) => { const t = String(s ?? '').replace(/_/g, ' '); return t.charAt(0).toUpperCase() + t.slice(1); };

export const KIND_ICON = { demo: '\u260E', loss: '\u2716', reference: '\u2605', scout: '\u25C9', event: '\u2691', web: '\u2318', enablement: '\u2756', snapshot: '\u25D0', record: '\u25A6' };
