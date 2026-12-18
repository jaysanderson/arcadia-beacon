import { api, esc, md, fmtTime, trunc } from './lib.js';

const KIND = { llm: ['M', 'llm', 'Model thinks'], tool: ['T', 'tool', 'Tool call'], turn: ['*', 'turn', 'Run'], message: ['m', '', 'Message'] };

function stepLabel(s) {
  const e = s.events || [];
  if (e.includes('turn.started')) return 'Run started';
  if (e.includes('turn.completed')) return 'Run finished';
  if (e.includes('llm.started')) return 'Model call started';
  if (e.includes('llm.completed')) return s.tool ? 'Model decided to call a tool' : s.text ? 'Model wrote the answer' : 'Model finished thinking';
  if (e.includes('tool.requested')) return 'Tool requested';
  if (e.includes('tool.completed')) return 'Tool returned results';
  if (e.includes('messages.added') || e.includes('message.added')) return s.text ? 'Answer recorded' : s.tool ? 'Tool call recorded' : 'Instruction added';
  return e[0] || 'Step';
}
function finalHtml(f) {
  const t = String(f).replace(/```(?:json)?/g, '').trim();
  const a = t.indexOf('['), b = t.lastIndexOf(']');
  if (a >= 0 && b > a) {
    try { const arr = JSON.parse(t.slice(a, b + 1)); if (Array.isArray(arr)) return `<div class="small" style="margin-bottom:6px">${arr.length} insight record${arr.length === 1 ? '' : 's'} emitted. They appear on the Action board.</div><details><summary class="small muted" style="cursor:pointer">Show the raw JSON the agent returned</summary><pre class="mono" style="white-space:pre-wrap;background:#f2f4f7;padding:12px;border-radius:8px;margin:8px 0 0;font-size:12px">${esc(JSON.stringify(arr, null, 2))}</pre></details>`; } catch { /* fall through */ }
  }
  return `<div class="md answer" style="font-size:14.5px">${md(f)}</div>`;
}

export function renderRun(r) {
  const steps = (r.steps || []).filter((s) => (s.events || []).some((e) => ['turn.started', 'turn.completed', 'llm.completed', 'tool.completed'].includes(e)) || s.tool);
  const u = r.usage || {};
  return `<div class="row" style="margin-bottom:12px"><span class="chip ${r.status === 'succeeded' ? 'green' : r.status === 'failed' ? 'red' : 'amber'}">${esc(r.status)}</span><span class="xs muted mono">run ${esc(r.id.slice(0, 8))}</span>${u.estimated_usd != null && r.status === 'succeeded' ? `<span class="xs muted">${(u.input_tokens || 0).toLocaleString('en-AU')} tokens in, ${(u.output_tokens || 0).toLocaleString('en-AU')} out - about US$${u.estimated_usd.toFixed(4)}</span>` : ''}</div>
  <div class="trace">${steps.map((s, i) => { const [g, c] = KIND[s.kind] || KIND.message; return `<div class="st"><div class="dot ${c}">${g}</div><div class="bd"><b>${esc(stepLabel(s))}</b><span class="t">${s.at != null ? '+' + s.at.toFixed(1) + ' s' : ''}${s.seconds ? ' - took ' + s.seconds + ' s' : ''}</span>${s.model ? `<span class="chip" style="margin-left:8px">${esc(s.model)}</span>` : ''}${s.tool ? `<pre>${esc(s.tool)}(${esc(trunc(s.tool_args || '', 420))})</pre>` : ''}${s.reasoning && !s.tool ? `<pre>${esc(trunc(s.reasoning.replace(/\*\*/g, ''), 280))}</pre>` : ''}</div></div>`; }).join('') || '<div class="muted small">Waiting for the first step</div>'}</div>
  ${r.final ? `<div style="margin-top:14px;padding-top:14px;border-top:1px solid var(--line)"><div class="xs muted" style="font-weight:700;letter-spacing:.08em;margin-bottom:8px">AGENT OUTPUT</div>${finalHtml(r.final)}</div>` : ''}
  ${r.error ? `<div class="state err"><h3>The run reported an error</h3><div>${esc(JSON.stringify(r.error).slice(0, 300))}</div></div>` : ''}`;
}

export function elapsedSecs(r, t0) {
  const started = r.started ? new Date(r.started.endsWith('Z') ? r.started : r.started + 'Z').getTime() : t0;
  return Math.max(0, Math.round((Date.now() - Math.min(started, Date.now())) / 1000));
}

// Poll one run until it finishes. onUpdate(run, secs) is called each time; the caller draws the state.
// Stops after capMs with a visible, honest message (the run itself keeps going on the platform).
export function pollRun(agentId, runId, onUpdate, { capMs = 240000, every = 3000 } = {}) {
  let stop = false, timer = null;
  const t0 = Date.now();
  const tick = async () => {
    if (stop) return;
    try {
      const r = await api(`/api/agents/${agentId}/runs/${runId}`, { timeout: 25000 });
      const live = r.status === 'queued' || r.status === 'running';
      const secs = elapsedSecs(r, t0);
      onUpdate({ run: r, live, secs, capped: false });
      if (live) {
        if (Date.now() - t0 > capMs) { onUpdate({ run: r, live, secs, capped: true }); return; }
        timer = setTimeout(tick, every);
      }
    } catch (e) { onUpdate({ error: e }); }
  };
  tick();
  return () => { stop = true; clearTimeout(timer); };
}
