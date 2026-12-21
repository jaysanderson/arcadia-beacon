# APPROVED - Beacon (Marketing Intelligence Studio for Arcadia Software, on the Progress Data Platform)

**Date:** 19 Dec 2026 (AEDT); re-certified same day after two GM-directed material changes (below)
**Re-certification (19 Dec 2026, second seal):** (1) full visual retheme to the modern-martech
bar (GM directive) - light surfaces, indigo primary, orange competitor accent, WCAG contrast
fixes; theme-only, no copy/logic/number changes; beacon-dop room-test PASS, beacon-qa
regression PASS. (2) NEW "Threads" page (GM commission) - knowledge-graph cross-silo threads
("linked through extracted facts"): entity picker -> live SPARQL+SQL hops labelled by engine,
honest dashed gap nodes with positive-control-proven absence, value rollup + agent action
quoted only from a matching board card, every node opening real evidence, zero model calls.
Builder's worked queries live-verified (threads-graph-queries.md); beacon-dop visual PASS at
both widths; beacon-qa functional PASS (all starters, drawers, arithmetic agreeing across
surfaces); lead eyeballed the deployed pricing and Corvexa threads. Known accepted: connector
lines can cross cards on dense threads (edge-routing engine not warranted); campaign_mentioned
edges are display-only free text; the compliance thread's snapshot doc arrives with Phase 2.

**Re-certification (20 Dec 2026, third seal) - Domo/BI connectivity (GM commission):** the live
state is the superset at git 418a7d9 (Fly version 29, one machine): five authenticated pull feeds
(`/api/feeds/{name}.json|.csv`, dedicated revocable FEED_TOKEN - never the platform key, unmetered
catalog SQL, 60 req/min cap), an on-run-completion Domo webhook (unset = inert, honest "Not
configured" state), and `tools/domo_push.py` (pydomo push + --csv export) as a coexisting local
tool. beacon-qa live PASS: index, 10/10 feeds, auth negatives, Basic auth, 429 behaviour, webhook
HMAC + no-double-push, both test suites, Governance/reveal truthful and visually clean at 1440 and
390px. Intended disclosure: the reveal prints the feed paths (no secret). Known accepted: unused
stale FEED_TOKEN Fly secret pending post-session cleanup. Incident note: the shape flip-flopped
across crossed dispatches before sealing - protocol lessons encoded in
`content/sop/reference/team-and-protocol.md` (countermand/drain-inbox/hash-anchoring).

**Original certification:**
**Live:** https://arcadia-beacon.fly.dev (Fly org arag-sales-engineering, Sydney; repo jaysanderson/arcadia-beacon, private)
**Code state at approval:** code freeze of 19 Dec 2026 (post DoP copy round)
**Platform:** PDP project "Marketing Intelligence - Arcadia" (15f12058), 44-resource disclosed-synthetic corpus, ten agents pinned to cheapest capable models before first upload.

## What it is
A marketing-intelligence prototype built ON the Progress Data Platform API: the Action Board
renders only real `marketing-insight` agent output (ranked, with evidence chips resolving to
sources); structured GA-style analytics and unstructured content/calls/scout findings in one
system; LLM-visibility tracking with the 15 Dec flip and its driving domain; the message-gap
arc (4 calls raise pricing, 0 of 6 content pieces address it); cited Q&A; chat with SQL
receipts; a QBR writing studio with a post-build quality gate that holds back defective
drafts honestly; governance with real model pins and per-gesture costs. Everything a real
platform call; corpus disclosed synthetic. PDP only - no ARAG.

## Gates cleared
1. **Functional/adversarial (beacon-qa, demo-tester):** 4 rounds, PASS 19 Dec 2026 -
   leak classes closed with fixture suites, ground truths verified live, unattended QBR
   witnessed end to end (gated draft, 33 badges, 13 sources, zero inventions),
   mobile clean. Evidence: scratchpad beacon-qa/..r4.
2. **Brand/DoP walk (beacon-dop, qa-reviewer):** majors cleared on re-walk 19 Dec 2026;
   remaining items adjudicated by the lead (below). Evidence: scratchpad beacon-dop/, r2/.
3. **Lead PMM gate:** PASS - "It answers the question a CMO actually asks - 'what should
   we do, and can you prove it' - with receipts on every card. I'd put my name to it."

## Lead adjudications on record
- AUD deal values: accepted - a fictional company's own deal data, not product pricing;
  corpus canonical.
- The driving-domain URL string on the Action Board: accepted - the domain is the evidence.
- Deliberate data-location disclosure in the reveal: intended honesty (DoP s2 amendment,
  commit 555e265).

## Known accepted residuals (fixed in the staged 1 Jan corpus batch)
- "Fabric 3.0" fictional competitor product name collides with Microsoft Fabric -
  renames to a collision-free name across 10 corpus docs + 3 rows (phase2-plan.md).
- SF-03 "compliance pack : scheduled" punctuation; Drayfield sourced-after-created
  timeline (created_date fix, moves no arc numbers).
- QBR draft quality is platform-dependent run to run; the app's quality gate holds back
  any defective draft with findings and a one-click retry (witnessed live). Demo guidance:
  pre-generate the QBR or start it in the first minute (5-15 min).

## Config activation, 21 Dec 2026 (no code change)
`DOMO_WEBHOOK_URL` and `DOMO_WEBHOOK_SECRET` were set as Fly secrets, activating the already
certified feeds feature (code at 418a7d9 unchanged). The target is a JSON Webhook dataset in the
demo Domo instance. Notes: `push-latest` skips a run it has already pushed in the current machine
lifetime (the memory is cleared by a machine restart), and Domo appends rows, so a repeat push adds
copies. The local `tools/domo_push.py` gained a pipeline_status column, two cited-flag columns and a
reshaped AI citations dataset; it is repo-only tooling and is not deployed.

Certificate does not clear outbound use (hard rule 10). A material change voids it.
