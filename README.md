# Covenant - contract intelligence workbench (demo app on Progress Data Platform)

A fictional customer brand ("Covenant") presenting a legal-ops workbench that runs entirely on the
Progress Data Platform API. FastAPI proxy + static vanilla-JS frontend. The platform key lives only on
the server (`PDP_NUA_KEY`); the browser never sees it. Corpus: 18 real public contracts from CUAD
(The Atticus Project, CC-BY-4.0). Synthetic brand, real data, disclosed in the "How this works" reveal.

## Run locally
    python -m venv .venv && .venv/bin/pip install -r requirements.txt
    cp .env.example .env   # fill in PDP_NUA_KEY, ids
    .venv/bin/uvicorn app:app --port 8765

## Deploy (Fly)
    flyctl apps create covenant-contracts
    flyctl secrets set PDP_NUA_KEY=... PDP_ACCOUNT_ID=... PDP_PROJECT_ID=... PDP_DATASET_ID=... PIN_MODEL=gemini-2.5-flash-lite -a covenant-contracts
    flyctl deploy -a covenant-contracts --ha=false

## 30-second reset
    python seed.py --purge     # removes demo uploads and generated review documents, verifies 18 contracts, pins and facts

## Cost safety
Every model call pins `gemini-2.5-flash-lite` and reads the echo back (the writing studio PATCHes the document model
and reads it back, because new documents default to a premium model). Metered gestures are capped in `meter.py`.
See docs/DEMO.md for the per-gesture cost table.

## Panels and the platform capability behind each
Portfolio (catalog SQL, saved visualisations), Ask (streamed grounded answers), Search (project search + facts SQL),
Contracts (resource/chunk reads), Relationships (SPARQL), Agents (definitions, test runs, traces), Writing studio
(assisted writing pipeline), Add a contract (upload + enrichment), Governance (activity, access, config), reveal (live MCP tools/list).
