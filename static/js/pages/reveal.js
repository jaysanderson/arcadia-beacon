import { $, api, esc, failure } from '../lib.js';

const SURFACES = [
  ['Action board', 'The cards are the JSON records the insight agent returned on its last run; evidence chips resolve to passages and table rows read live from the project. Status is kept in your browser only.', 'Agent runs and traces, chunk reads, catalog SQL'],
  ['Analytics', 'Campaign spend against pipeline is one SQL join across two structured tables; charts are saved visualisations that re-run their SQL on every view.', 'Catalog SQL, visualisation render'],
  ['Questions', 'Streamed, grounded answer over calls, content, findings and AI snapshots; each cited span maps to the exact passage the platform retrieved.', 'Retrieval-augmented answer (streaming)'],
  ['Threads', 'One entity followed across silos. Calls, accounts, opportunities, content and AI-answer snapshots are joined in the knowledge graph through shared extracted facts; rollups and trends come from SQL. No model is called.', 'Catalog SPARQL, catalog SQL'],
  ['Journeys', 'One account assembled from the opportunities table, the campaign table and the facts extracted from its calls; a SPARQL query shows the same account in the knowledge graph.', 'Catalog SQL, catalog SPARQL'],
  ['LLM visibility', 'Probe results read from a structured table; the answer snapshots are documents the platform chunked, so each citation resolves to text.', 'Catalog SQL, resource and chunk reads'],
  ['Message gap', 'Objection facts extracted from call transcripts counted against the objections the content addresses, by one query over the extracted-facts table.', 'Catalog SQL over extracted facts'],
  ['Signals', 'Market findings held as dated documents, plus the weekly insight agent: definition, schedule, an on-demand test run and its trace.', 'Resources, facts, agent definitions and test runs'],
  ['Chat agent', 'A conversation agent that picks a tool, runs real SQL or searches documents and answers; the trace shows the exact SQL.', 'Agent test runs, run traces'],
  ['QBR studio', 'Outline, section drafting with inline citations, review, build and export, all by the platform\'s assisted writing pipeline.', 'Assisted writing'],
  ['Governance', 'The platform\'s own audit trail, project access list, per-agent model settings and this app\'s metering counters.', 'Activity, access control, project config'],
];
const MARKERS = [
  ['Synthetic data', 'Arcadia Software, its competitor Corvexa, every account, person, call, campaign figure, analytics row, AI answer and market finding is fictional and was authored for this prototype to demonstrate the platform\'s real mechanisms.'],
  ['Assumed already loaded', 'The data is shown as it would look once it has landed in the platform. No live connection to a CRM, analytics or ad tool is built or implied.'],
  ['Insight agent', 'Scheduled for Monday 21:00 UTC but switched off on purpose. The test run executes the same agent on demand. The board shows only what that agent returned.'],
  ['Chat agent', 'Writes its own SQL on the cheapest model tier, so it can get a query wrong outside the shapes its prompt covers. The trace is the receipt.'],
  ['Extracted facts', 'Produced by a small language model, so treat them as a first pass. Cited answers quote the passage and take precedence.'],
  ['Entities and concepts', 'This project has no ontology, so the platform records no entity mentions or concepts. The journey graph uses stored fact triples instead.'],
  ['Event drill-down', 'The row-level event view (spend, attendance, leads, opportunity) lands with the next data load; the event summaries and campaign figures are live now.'],
  ['Attribution', 'Journeys show the touches in the data. Beacon does not claim to solve multi-touch attribution; whichever model a team chooses can be written as SQL over the same tables.'],
];

function arch() {
  const box = (x, y, w, h, t, s, fill = '#fff', stroke = '#d0d5dd') => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="10" fill="${fill}" stroke="${stroke}"/><text class="h" x="${x + 14}" y="${y + 24}">${t}</text>${s.map((l, i) => `<text class="s" x="${x + 14}" y="${y + 44 + i * 16}">${l}</text>`).join('')}`;
  const arrow = (x1, y1, x2, y2) => `<path d="M${x1},${y1} L${x2},${y2}" stroke="#7a8599" stroke-width="1.6" marker-end="url(#ah)"/>`;
  return `<svg viewBox="0 0 980 360" width="100%" role="img" aria-label="Architecture: browser to Beacon server to the data platform"><defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#7a8599"/></marker></defs>
    ${box(10, 120, 190, 110, 'Browser', ['Beacon interface', 'No keys, no platform URLs', 'Streams answers and runs'], '#f9fafb')}
    ${box(262, 100, 230, 150, 'Beacon server', ['Small proxy app', 'Holds the platform key as a', 'server-side secret', 'Pins the cheap model, reads it back', 'Counts metered gestures'], '#101828', '#101828').replace(/class="h"/g, 'class="h" style="fill:#ffffff"').replace(/class="s"/g, 'class="s" style="fill:#98a2b3"')}
    <rect x="556" y="14" width="414" height="332" rx="14" fill="#eeedfe" stroke="#d4cffc"/><text class="h" x="574" y="40" style="fill:#3f30c4">Progress Data Platform (one project)</text>
    ${box(576, 58, 180, 130, 'Data', ['Structured tables', 'Documents and chunks', 'Fact extraction', 'Knowledge graph'])}
    ${box(776, 58, 178, 130, 'Query', ['Catalog SQL and SPARQL', 'Retrieval and search', 'Saved visualisations', 'Grounded answers'])}
    ${box(576, 204, 180, 128, 'Act', ['Agents and test runs', 'Assisted writing', 'Per-project MCP endpoint'])}
    ${box(776, 204, 178, 128, 'Govern', ['Activity audit trail', 'Project access control', 'Per-agent model settings'])}
    ${arrow(200, 175, 260, 175)}${arrow(260, 190, 200, 190)}${arrow(492, 175, 552, 175)}${arrow(552, 190, 492, 190)}
    <text class="s" x="204" y="166">HTTPS</text><text class="s" x="498" y="166">API, key</text></svg>`;
}

function archM() {
  const box = (x, y, w, h, t, ls, fill = '#fff', stroke = '#d0d5dd', dark = false) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="10" fill="${fill}" stroke="${stroke}"/><text class="h" x="${x + 14}" y="${y + 24}"${dark ? ' style="fill:#ffffff"' : ''}>${t}</text>${ls.map((l, i) => `<text class="s" x="${x + 14}" y="${y + 44 + i * 16}"${dark ? ' style="fill:#98a2b3"' : ''}>${l}</text>`).join('')}`;
  const down = (x, y1, y2) => `<path d="M${x},${y1} L${x},${y2}" stroke="#7a8599" stroke-width="1.6" marker-end="url(#ahm)"/>`;
  return `<svg viewBox="0 0 360 640" width="100%" role="img" aria-label="Architecture: browser to Beacon server to the data platform"><defs><marker id="ahm" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#7a8599"/></marker></defs>
    ${box(10, 8, 340, 84, 'Browser', ['Beacon interface', 'No keys, no platform URLs'], '#f9fafb')}
    ${down(180, 94, 128)}<text class="s" x="190" y="116">HTTPS</text>
    ${box(10, 130, 340, 118, 'Beacon server', ['Small proxy app', 'Holds the platform key as a server-side secret', 'Pins the cheap model, reads it back', 'Counts metered gestures'], '#101828', '#101828', true)}
    ${down(180, 250, 284)}<text class="s" x="190" y="272">API, key</text>
    <rect x="10" y="286" width="340" height="346" rx="14" fill="#eeedfe" stroke="#d4cffc"/><text class="h" x="24" y="312" style="fill:#3f30c4">Progress Data Platform</text>
    ${box(22, 328, 158, 140, 'Data', ['Structured tables', 'Documents, chunks', 'Fact extraction', 'Knowledge graph'])}
    ${box(188, 328, 150, 140, 'Query', ['SQL and SPARQL', 'Retrieval, search', 'Visualisations', 'Grounded answers'])}
    ${box(22, 480, 158, 140, 'Act', ['Agents, test runs', 'Assisted writing', 'MCP endpoint'])}
    ${box(188, 480, 150, 140, 'Govern', ['Activity audit', 'Access control', 'Per-agent models'])}</svg>`;
}

export async function openReveal() {
  const m = $('#modal'); const scrim = $('#scrim');
  const close = () => { m.hidden = true; scrim.classList.remove('on'); document.removeEventListener('keydown', onKey); $('#how-btn').focus(); };
  const onKey = (e) => { if (e.key === 'Escape') close(); };
  m.hidden = false; scrim.classList.add('on'); document.addEventListener('keydown', onKey);
  scrim.onclick = close;
  m.innerHTML = `<div class="modal-h"><div><div class="eyebrow" style="margin:0 0 4px">Under the hood</div><h2 id="modal-title">How Beacon works</h2></div><button class="icon-btn" id="mx" aria-label="Close"><svg viewBox="0 0 24 24" width="20" height="20"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round"/></svg></button></div>
  <div class="modal-b"><section><p style="max-width:75ch;margin:0">Beacon is a fictional marketing intelligence product for the fictional company Arcadia Software. Every panel is a real call to <b>Progress Data Platform</b>, which does the heavy lifting: it holds structured data (campaigns, opportunities, web analytics, AI-visibility probes) and unstructured data (call transcripts, content, market findings) in one governed project, enriches both, joins them, answers questions with citations, runs agents and writes documents. Beacon only presents it.</p></section>
    <section><h3>Request path</h3><div class="arch"><div class="arch-d">${arch()}</div><div class="arch-m">${archM()}</div></div></section>
    <section><h3>What each screen calls</h3><div class="card"><div class="tablewrap" style="max-height:none"><table class="t"><thead><tr><th>Screen</th><th>What happens</th><th>Platform capability</th></tr></thead><tbody>${SURFACES.map(([a, b, c]) => `<tr><td class="title">${a}</td><td>${esc(b)}</td><td class="small muted">${esc(c)}</td></tr>`).join('')}</tbody></table></div></div></section>
    <section><h3>How a thread is built</h3><div class="card"><div class="card-b small" style="line-height:1.7"><p style="margin-top:0">A thread is a path, not a hairball: every line drawn is a row a query returned, and every hop is labelled with the engine that answered it. The project has no entity extraction, so the graph links documents through <b>facts the platform extracted</b> (objection theme, account name, competitor named, campaign code, cited source URL) that two records share. That join is exact and deterministic.</p>
      <table class="t"><thead><tr><th>Hop</th><th>Engine</th><th>Joins on</th></tr></thead><tbody>
      <tr><td>Calls and reviews that raise an objection or request</td><td>Knowledge graph (SPARQL)</td><td>The extracted objection or feature-request fact</td></tr>
      <tr><td>Calls to accounts and opportunities</td><td>Knowledge graph (SPARQL)</td><td>Account name, shared by call documents and opportunity rows</td></tr>
      <tr><td>Content that answers an objection</td><td>Knowledge graph (SPARQL)</td><td>The content's "objections addressed" fact. Empty means a gap, and the thread shows it</td></tr>
      <tr><td>Competitor across calls, signals, enablement and AI answers</td><td>Knowledge graph (SPARQL)</td><td>The competitor-named facts on each document type</td></tr>
      <tr><td>AI answers to the content they cited</td><td>Knowledge graph (SPARQL)</td><td>Cited source URL equals content URL</td></tr>
      <tr><td>Campaign to opportunities</td><td>Knowledge graph (SPARQL)</td><td>Campaign code equals the opportunity's source campaign</td></tr>
      <tr><td>Campaign record, web trend, AI citation share, totals</td><td>SQL</td><td>The typed tables; aggregates are never pushed into the graph</td></tr></tbody></table>
      <p style="margin:12px 0 0">Threads are free: no model call is made, and the action line shows an insight-agent recommendation only when a card on the Action board names the same thing. The exact queries behind each thread are on its page under "How this thread was built".</p></div></div></section>
    <section id="bifeeds"><h3>BI feeds</h3><div class="card"><div class="card-b small" style="line-height:1.7"><p style="margin-top:0">Beacon can serve its data to a BI tool such as Domo, in two ways. Both leave the platform key on the Beacon server: a BI tool never sees it.</p>
      <p><b>Pull.</b> Five authenticated feeds (campaign spend and pipeline, weekly traffic, opportunities by stage, insight-agent findings, AI-visibility probes) at <span class="mono">/api/feeds/&lt;name&gt;.json</span> and <span class="mono">.csv</span>. They are read with catalog SQL, so a pull is <b>unmetered</b>: no model is called and no platform tokens are spent. Each feed has its own revocable credential (a bearer token, or HTTP Basic with the token as the password), is capped at 100 rows and is rate limited. The column list for each is at <span class="mono">/api/feeds</span>.</p>
      <p style="margin-bottom:0"><b>Push.</b> When an insight run started in Beacon finishes, each finding can be posted as one flat JSON row to a Domo webhook address, with an optional HMAC signature. Nothing is sent until that address is configured, and it is not configured now unless the status below says so.</p><div id="feedstat" class="xs muted" style="margin-top:10px">Reading status...</div></div></div></section>
    <section id="mcp"><h3>The project's own tool endpoint, live</h3><div class="skel" style="height:90px"></div></section>
    <section><h3>Honest markers</h3><div class="stack" style="gap:10px">${MARKERS.map(([a, b]) => `<div class="marker"><div><b>${esc(a)}.</b> ${esc(b)}</div></div>`).join('')}</div></section>
    <section id="meter"><h3>What costs money</h3><div class="skel" style="height:90px"></div></section>
    <section><h3>What is real and what is synthetic</h3><div class="card"><div class="card-b small" style="line-height:1.7"><p><b>All data in this prototype is synthetic and disclosed:</b> a fictional vendor (Arcadia Software), a fictional competitor (Corvexa), and fictional accounts, analytics, LLM answers and market signals, authored 18 Dec 2026 to demonstrate the platform's real mechanisms. The platform, the tools, the queries, the agents and the citations are real and run live on every action.</p><p style="margin:0"><b>Sandbox note.</b> This demo runs on a shared sandbox deployment of the platform. The data is synthetic, so where it is hosted does not matter here; a customer with data-residency obligations would need a region match before loading real marketing or customer data.</p></div></div></section></div>`;
  $('#mx').addEventListener('click', close); $('#mx').focus();
  api('/api/feeds/status', { timeout: 20000 }).then((f) => { const el = $('#feedstat'); if (el) el.textContent = `Right now: pull feeds ${f.feeds_enabled ? 'enabled (token required)' : 'not enabled'}. Domo push: ${f.configured ? 'configured' + (f.last_push_at ? ', last push ' + f.last_push_at + ' (' + f.last_push_rows + ' rows)' : ', nothing pushed yet') : 'not configured'}.`; }).catch(() => { const el = $('#feedstat'); if (el) el.textContent = ''; });
  try {
    const r = await api('/api/reveal', { timeout: 40000 });
    $('#mcp').innerHTML = `<h3>The project's own tool endpoint, live</h3>` + (r.mcp ? `<p class="small muted" style="margin:0 0 12px">Every project exposes a standard tool server so outside AI clients can query the same data. This is its live tool list, fetched ${esc(r.mcp.fetched_at)} from server "${esc(r.mcp.server.name || '')}".</p><div class="tools">${r.mcp.tools.map((t) => `<div class="tool"><b>${esc(t.name)}</b><p>${esc(t.description)}</p></div>`).join('')}</div>` : `<div class="state err"><h3>Tool list unavailable</h3><div>${esc(r.mcp_error || '')}</div></div>`);
    $('#meter').innerHTML = `<h3>What costs money</h3><p class="small muted" style="margin:0 0 12px">Reading, charts, SQL, SPARQL and the graph are free of model calls. These gestures call a model, always the cheapest tier (<span class="mono">${esc(r.model)}</span>), and are capped so a shared demo cannot run up a bill.</p><div class="card"><div class="tablewrap" style="max-height:none"><table class="t"><thead><tr><th>Gesture</th><th>What runs</th><th>About</th><th>Cap</th><th>Used</th></tr></thead><tbody>${r.meter.map((x) => `<tr><td class="title">${esc(x.class === 'answer' ? 'Questions' : x.class === 'agent' ? 'Agent run' : 'QBR draft')}</td><td>${esc(x.what)}</td><td>${x.class === 'answer' ? 'Up to US$0.001 each (estimated)' : x.class === 'agent' ? 'US$0.001 to 0.009 each, varies with run depth' : 'US$0.01 to 0.04 each'}</td><td>${x.limit} per ${x.window}</td><td>${x.used}</td></tr>`).join('')}</tbody></table></div></div><p class="xs muted" style="margin:10px 0 0">Agent runs are measured: the platform reports exact token usage and each run trace shows its cost. Answers and QBR drafts are estimated from token volumes, because the platform does not report them. Every call is on the cheapest model tier and the app counts and caps each gesture.</p>`;
  } catch (e) { $('#mcp').innerHTML = failure(e); $('#meter').innerHTML = ''; }
}
