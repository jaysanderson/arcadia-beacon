# Beacon - five-minute demo narrative

**Setup (30 seconds):** `python seed.py --purge` (or the live app is already clean). Desktop browser.
Say once, up front: Beacon is a fictional product for a fictional vendor (Arcadia Software); every account, call, statistic
and AI-assistant answer is synthetic and disclosed. The mechanisms underneath are the real Progress Data Platform.

**The story:** "A marketing team's data lives in two worlds: rows (campaigns, pipeline, web analytics) and words (sales
calls, content, market signals). Here is one platform reading both, and an agent that turns them into things to do."

| Min | Screen | What to click | What to say | Wow moment |
|---|---|---|---|---|
| 0:00 | Action board | Land on home. Read card 1 (product objections, $1.75M cited). Click an evidence chip. | "These cards are written by the platform's insight agent from calls, content, campaigns and analytics. I did not type any of it." | The evidence chip opens the exact call transcript the agent relied on. |
| 1:00 | Action board | Open the message-gap card (pricing: 4 calls, 0 content pieces). Click "Message gap". | "Buyers raise price in four calls; none of our six content pieces addresses it." | Left column is what buyers said, right column is what we published: 0 of 6. |
| 1:45 | Journeys | Pick Tessergate Systems. | "One account: its calls, its stalled opportunity, and the campaign that last touched it, as a graph." | Stalled deals ($790k across three accounts) all trace to the same last-touch campaign. |
| 2:30 | LLM visibility | Open "Remote operations". | "When buyers ask AI assistants, who gets cited? Corvexa owns compliance and comparison; Arcadia flipped remote operations after one blog post." | The 1 Dec to 15 Dec flip is a real row change, with the answer snapshots behind it. |
| 3:15 | Analytics | Read the campaign table. | "One SQL join of structured campaign and opportunity rows." | Field Day returns 17.4x; three campaigns sourced nothing. Events drill-down is declared as landing with the next data phase. |
| 3:45 | Questions | Ask "Which objections come up most often in sales calls, and which deals are affected?" | "Grounded answer across transcripts, cited." | Numbered citations open the source call. |
| 4:15 | Chat agent | Ask "How much pipeline is stalled, and which accounts?" | "An agent writing its own SQL; this is the trace." | $790,000 across three named accounts, with the tool call visible. |
| 4:40 | How this works | Open the reveal. | "The key never touches the browser. Everything synthetic is labelled." | Live tool list from the project's own tool server. |

**Optional:** press "Run the insight agent now" on the Action board (about 45 seconds, US$0.001 to 0.009). The board
refreshes from the new run. The QBR studio takes about five to fifteen minutes (the platform review pass is most of it), so never wait on it live: either generate it before the meeting and open it from "Documents on the platform", or press Draft the QBR in the first minute and return to it near the close. Every draft passes an automatic quality gate (all four sections present, every citation resolving to a real project document, at least four distinct sources). A draft that fails is held back with its findings, and you can Draft again or View anyway; check the draft you plan to show before the meeting.

## Per-gesture cost (all on gemini-2.5-flash-lite, pinned and read back)
| Gesture | Model calls | Cost | Cap on the shared demo |
|---|---|---|---|
| Question | 1 | up to US$0.001 each (estimated) | 40 per hour |
| Chat agent run | 1 or 2 plus a SQL tool call | US$0.001 to 0.009 each, varies with run depth (measured: about US$0.0007, one chat run, 9 s) | 8 per hour |
| Insight agent run | 5 queries plus the written records | US$0.001 to 0.009 each, varies with run depth (measured: US$0.0054 and US$0.0090 insight runs, 46 s and longer) | 8 per hour |
| QBR draft | outline + sections + review + build; a short outline or a failed section is redone once | about US$0.01 to 0.04 | 3 per day |

A full five-minute run: roughly US$0.02 to 0.03. Reading, charts, SQL and the graph are free of model calls.

## Honest markers to say out loud if asked
All data is synthetic and disclosed. The insight agent is dormant by design (scheduled Mondays 21:00 UTC, never enabled);
the board shows its latest on-demand run. Event ROI drill-down lands with the next data phase. The visibility probes and
analytics collection are assumed already run; no live integrations exist. Agent output can be wrong, so the evidence
chips are the check. The platform is US-region only today (sandbox note, say it if residency comes up).
