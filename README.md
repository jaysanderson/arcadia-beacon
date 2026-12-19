# Beacon - marketing intelligence studio (demo app on the Progress Data Platform)

A fictional product ("Beacon") for a fictional vendor ("Arcadia Software", competitor "Corvexa") showing one platform
handling structured data (campaign, pipeline and web-analytics rows) and unstructured data (sales-call transcripts,
content, market-signal documents) together. FastAPI proxy plus a static vanilla-JS frontend. The platform key lives
only on the server (`PDP_NUA_KEY`); the browser never sees it. Everything is synthetic and disclosed in the
"How this works" reveal. No live integrations exist or are implied.

The home page is the Action Board: it renders only what the platform's insight agent emits (finding, evidence,
recommended action, value, confidence). Every other page is a supporting investigation (analytics, questions,
journeys, LLM visibility, message gap, signals, chat agent, QBR studio, governance).

## Run locally
    python -m venv .venv && .venv/bin/pip install -r requirements.txt
    cp .env.example .env   # PDP_NUA_KEY, PDP_ACCOUNT_ID, PDP_PROJECT_ID
    .venv/bin/uvicorn app:app --port 8766

Non-secret ids (typed-table names, agent names, visualisation ids) live in `config.json`.

## Deploy (Fly)
    flyctl apps create arcadia-beacon -o arag-sales-engineering
    flyctl secrets set PDP_NUA_KEY=... PDP_ACCOUNT_ID=... PDP_PROJECT_ID=... PIN_MODEL=gemini-2.5-flash-lite -a arcadia-beacon
    flyctl deploy -a arcadia-beacon --ha=false

## 30-second reset
    python seed.py --purge     # removes generated QBR drafts, then verifies documents, table row counts and agent model pins
    python seed.py --check     # verification only

## Cost safety
Every model call pins `gemini-2.5-flash-lite` and reads the echo back (the QBR studio PATCHes the document model and
reads it back, because new documents default to a premium model). The insight agent is dormant by design (never
enabled; the app triggers it on demand) and carries a run-cumulative output breaker; do not lower it. Metered gestures
are capped in `meter.py`. See docs/DEMO.md for the per-gesture cost table.

## Panels and the platform capability behind each
Action Board (agent run records, evidence resolved against resources), Analytics (catalog SQL, saved visualisations),
Questions (streamed grounded answers), Journeys (SPARQL and the knowledge graph), LLM visibility and Message gap (SQL over
typed tables and extracted facts), Signals (document facts), Chat agent and insight agent (agent test runs with traces),
QBR studio (assisted writing pipeline), Governance (activity, access, config), reveal (live MCP tools/list).

## Domo push script (optional)

`tools/domo_push.py` reads the project over unmetered catalog SQL and flattens five datasets (campaign spend and pipeline, opportunities
by stage, weekly traffic, insight-agent findings one row per finding, AI-answer visibility). `--csv` writes them to `tools/out/` (for a
manual Domo upload or inspection, no Domo credentials needed). With `DOMO_CLIENT_ID` and `DOMO_CLIENT_SECRET` in `.env` and
`pip install pydomo`, running without `--csv` creates or REPLACES the five datasets in Domo; `--watch` re-pushes the findings when a new
insight run succeeds. Without credentials it explains and exits. It adds no endpoint to the deployed app.
