"""Dataset descriptions and per-column descriptions (with synonyms where a column has a natural alternative name) for the flagship datasets.
Read by flagship_push.py (dataset description at creation) and by tools/domo_showcase/flagship_dict.py (column descriptions and AI Dictionary)."""
from flagship_data import AUTH, FICT

ASOF = ("as_of_date", ("Reference date for every days-since figure in this dataset: 21 Dec 2026. Stored, not computed, so the numbers do not drift.", ["as of", "reporting date"]))

META = {
    "budget": dict(
        desc=FICT + AUTH + "Planned and actual marketing spend for each campaign in each month, May to December 2026, in Australian dollars. Actual spend per campaign equals the campaign spend in 'Beacon - Campaign spend and pipeline'. Plan figures are authored.",
        cols=dict([
            ("month_start", ("First day of the month the spend falls in.", ["month", "period"])),
            ("campaign_id", ("Campaign code, for example CMP-002.", ["campaign code"])),
            ("campaign_name", ("Campaign name.", ["campaign", "programme"])),
            ("campaign_type", ("Kind of campaign: nurture, event, paid_social, webinar, paid_search, partner or competitive.", ["type"])),
            ("plan_aud", ("Planned spend for the campaign in the month, in AUD. Authored.", ["budget", "planned spend"])),
            ("actual_aud", ("Actual spend for the campaign in the month, in AUD.", ["spend", "cost", "actuals"])),
            ASOF])),
    "funnel": dict(
        desc=FICT + AUTH + "How far each campaign's audience got: one row per campaign per stage, from people reached through to closed won. Webinar and Field Day counts are the event summaries; opportunity counts equal the Salesforce export for every campaign; other counts are authored. Each row carries its own stage definition because a stage means something different for a webinar than for an email.",
        cols=dict([
            ("campaign_id", ("Campaign code, for example CMP-004.", ["campaign code"])),
            ("campaign_name", ("Campaign name.", ["campaign", "programme"])),
            ("stage_order", ("Position of the stage in the funnel, 1 (Reached) to 6 (Won).", ["step", "stage number"])),
            ("stage_name", ("Funnel stage: Reached, Engaged, Meeting, CRM lead, Opportunity or Won.", ["stage", "funnel step"])),
            ("count", ("Number of people, meetings, leads or opportunities at this stage. The unit is in the stage definition.", ["number", "volume", "people"])),
            ("stage_definition", ("What the stage counts for this campaign, in plain words.", ["definition", "unit"])),
            ("target_count", ("Target for the stage where the corpus has one (webinar meetings: 5 percent of live attendees, 30). Blank elsewhere.", ["target", "goal"])),
            ("follow_up_lag_days", ("Average days between Field Day and follow-up for attendees who did not become opportunities: 9. Blank for other rows.", ["response time", "lag"])),
            ("follow_up_lag_target_days", ("Target follow-up lag in days: 5. Blank for other rows.", ["lag target"]))])),
    "history": dict(
        desc=FICT + AUTH + "One row per opportunity per stage it entered: when it entered, when it left, the amount, the last customer activity and the objection and competitor on the deal. Created dates, close dates, amounts and final stage equal the Salesforce export, which is the source of the $2,955,000 pipeline. Activity dates for the three stalled deals are the recorded call dates; later activity on healthy deals is authored. Days silent and days to close are counted from the as-of date and are blank for closed deals.",
        cols=dict([
            ("opp_id", ("Opportunity code, for example OPP-1001.", ["opportunity id", "deal id"])),
            ("account_name", ("Customer account the opportunity belongs to.", ["account", "customer", "company"])),
            ("opp_name", ("Opportunity name.", ["deal", "opportunity"])),
            ("stage", ("Stage entered: qualified, proposal, negotiation, stalled, closed_won or closed_lost.", ["deal stage"])),
            ("entered_date", ("Date the opportunity entered this stage.", ["stage start", "date entered"])),
            ("exited_date", ("Date it left this stage for the next one. Blank on the current stage.", ["stage end", "date left"])),
            ("is_current_stage", ("1 when this row is the stage the opportunity is in at the as-of date, otherwise 0. Filter to 1 to count each deal once.", ["current", "latest stage"])),
            ("amount_aud", ("Opportunity value in AUD. Repeats on every row of the same deal, so filter to current stage before summing.", ["value", "pipeline", "deal size"])),
            ("created_date", ("Date the opportunity was created in Salesforce.", ["created", "opened"])),
            ("expected_close", ("Expected or actual close date.", ["close date"])),
            ("last_customer_activity_date", ("Date of the most recent customer conversation on the deal.", ["last contact", "last touch with customer"])),
            ("last_activity_type", ("What the last customer activity was, for example recorded call.", ["activity type"])),
            ("days_silent", ("Days from the last customer activity to the as-of date. Blank for closed deals.", ["days since contact", "time silent"])),
            ("days_to_expected_close", ("Days from the as-of date to the expected close. Blank for closed deals.", ["days to close", "time to close"])),
            ("source_campaign_id", ("Campaign credited with sourcing the opportunity in Salesforce.", ["source campaign"])),
            ("objection_theme", ("Main objection raised on the deal: pricing or product.", ["objection"])),
            ("competitor_in_deal", ("Competitor named on the deal, or none.", ["competitor"])),
            ASOF])),
    "touches": dict(
        desc=FICT + AUTH + "One row per touch on the path to each of the eight opportunities. A marketing touch is recorded when an account attended, clicked or replied to a campaign activity, or a campaign reached it through a channel; delivery alone is not a touch, and replay views, self-serve page visits and downloads after the last campaign touch are not counted here (they sit in the webinar activity tables). Sales calls appear as touches with no campaign so the order of events is clear. Source and last-touch campaign per deal equal the Salesforce export.",
        cols=dict([
            ("touch_id", ("Unique touch code.", ["id"])),
            ("opp_id", ("Opportunity the touch led to or sat inside.", ["opportunity id", "deal id"])),
            ("account_name", ("Customer account.", ["account", "customer"])),
            ("touch_date", ("Date of the touch.", ["date", "when"])),
            ("touch_order", ("Position of the touch in the deal's history, counting sales calls, 1 being the earliest.", ["sequence", "step"])),
            ("campaign_id", ("Campaign that made the touch. Blank for a sales call.", ["campaign code"])),
            ("campaign_name", ("Campaign name, or 'Sales conversation' for a call.", ["campaign", "programme"])),
            ("channel", ("Channel of the touch: linkedin, email, webinar, event, search, partner or call.", ["medium"])),
            ("touch_type", ("What happened: ad click, email, pricing email, content download, webinar, event, partner event or a call description.", ["activity", "type of touch"])),
            ("is_marketing_touch", ("1 for a marketing touch, 0 for a sales call.", ["marketing flag"])),
            ("is_first_touch", ("1 on the first marketing touch for the deal.", ["first touch"])),
            ("is_last_touch", ("1 on the last marketing touch for the deal.", ["last touch"])),
            ("opp_amount_aud", ("Value of the opportunity in AUD. Repeats on every touch for the deal.", ["deal value", "pipeline"])),
            ASOF])),
    "web": dict(
        desc=FICT + AUTH + "Weekly website sessions by channel and landing page, 5 Jan to 14 Dec 2026 (50 full weeks, Mondays). The six rows in the corpus web analytics file appear verbatim; other weeks are authored around them: the ANZ summer dip in January and late December, the September lift around Field Day, the pricing email's sessions rising while its conversion rate falls, and the telemetry blog's climb after its 8 Dec refresh.",
        cols=dict([
            ("week_start", ("Monday that starts the reporting week.", ["week", "date"])),
            ("channel", ("Traffic channel: email, organic search, paid social, paid search or direct.", ["source", "medium"])),
            ("session_campaign", ("Campaign tag on the visits.", ["utm campaign", "campaign"])),
            ("landing_page", ("First page of the visit, for example /pricing.", ["page", "landing url"])),
            ("sessions", ("Number of visits.", ["visits", "traffic"])),
            ("engaged_sessions", ("Visits that lasted over ten seconds or had a conversion or a second page view.", ["engaged visits"])),
            ("conversions", ("Conversion events such as a demo request.", ["leads", "goal completions"])),
            ("avg_engagement_time_sec", ("Average engaged time per visit, in seconds.", ["engagement time", "time on page"]))])),
    "objections": dict(
        desc=FICT + AUTH + "Facts read from the eight recorded sales calls (10 Nov to 4 Dec 2026): objections, feature requests and competitor mentions, one row per fact per call. Pricing was raised in four accounts worth $1,200,000 and product in four worth $1,755,000. Each row shows how many of the six content assets address its theme; none address pricing. Co-occurrence only: a deal raising pricing is not a deal that stalled because of pricing.",
        cols=dict([
            ("call_date", ("Date of the recorded call.", ["date", "when"])),
            ("account_name", ("Customer account on the call.", ["account", "customer"])),
            ("opp_id", ("Opportunity the call belongs to.", ["opportunity id", "deal id"])),
            ("fact_type", ("Kind of fact: objection, feature request or competitor mention.", ["type"])),
            ("theme", ("Buyer theme: pricing, product, compliance_reporting or platform_comparison.", ["topic", "subject"])),
            ("fact_value", ("What was said, summarised in one line.", ["detail", "what was said"])),
            ("opp_amount_aud", ("Value of the opportunity in AUD. Repeats for each fact on the same deal, so count each deal once before summing.", ["deal value", "pipeline"])),
            ("assets_addressing_theme", ("How many of the six content assets address this fact's theme (product objections use the compliance reporting theme).", ["content coverage"])),
            ("assets_total", ("Number of content assets considered: 6.", ["asset count"])),
            ASOF])),
    "coverage": dict(
        desc=FICT + AUTH + "Which of the six content assets address which buyer theme, one row per asset per theme, judged from the text of each document. Pricing and compliance reporting are covered by none of the six; only the 2024 blog carries out-of-date claims.",
        cols=dict([
            ("asset_id", ("Content asset code, for example CNT-04.", ["asset code"])),
            ("asset_name", ("Title of the content asset.", ["asset", "content"])),
            ("asset_type", ("Kind of asset: internal battle card, one-pager, blog post or web page.", ["format"])),
            ("theme", ("Buyer theme key, matching the AI answer visibility question categories: pricing, compliance_reporting, platform_comparison, remote_operations, implementation_speed or reference_stories.", ["topic", "subject"])),
            ("theme_label", ("Theme in plain words.", ["theme name"])),
            ("addresses_theme", ("1 when the asset addresses the theme, 0 when it does not.", ["covered", "coverage flag"])),
            ("evidence_note", ("The line in the asset that addresses the theme, or 'does not address this theme'.", ["reason", "evidence"])),
            ("last_updated", ("Date the asset was last updated.", ["updated", "freshness"])),
            ("has_stale_claims", ("1 when the asset still carries out-of-date pricing or roadmap claims.", ["out of date", "stale"])),
            ASOF])),
    "signals": dict(
        desc=FICT + AUTH + "A dated timeline of Arcadia's own activity and what the market did around it: Corvexa's pricing and product moves, an analyst note, a buyer survey and Arcadia's campaigns and content changes. Dates match the scout, event and campaign files. Dollar relevance is the open or stalled pipeline the signal relates to, with the basis written beside it.",
        cols=dict([
            ("signal_id", ("Unique signal code.", ["id"])),
            ("signal_date", ("Date of the signal (capture date for scout findings).", ["date", "when"])),
            ("signal_type", ("Kind of signal: Arcadia activity, competitor pricing, competitor launch, competitor hiring, analyst mention or market signal.", ["type"])),
            ("subject", ("Who the signal is about.", ["company", "who"])),
            ("summary", ("What happened, in one line.", ["description", "event"])),
            ("source_ref", ("Where the signal came from, for example scout finding SF-01.", ["source", "reference"])),
            ("relevance_to_open_pipeline_aud", ("Pipeline in AUD the signal relates to. Zero when no dollar link is claimed.", ["exposure", "pipeline at stake"])),
            ("relevance_basis", ("How the dollar relevance was worked out.", ["basis"])),
            ASOF])),
    "targets": dict(
        desc=FICT + "Authored synthetic targets, disclosed as such: they are not an Arcadia plan figure. Q1 2027 bookings target $750,000 is what the pipeline-coverage cards compare open pipeline against. Staged for Progress Data Platform ingest at the January 2027 reset; not a live platform read today.",
        cols=dict([
            ("quarter", ("Calendar quarter, for example 2027-Q1.", ["period"])),
            ("quarter_start", ("First day of the quarter.", ["start"])),
            ("pipeline_target_aud", ("Pipeline the business wants open for the quarter, in AUD. Authored.", ["pipeline goal"])),
            ("bookings_target_aud", ("Closed-won bookings wanted in the quarter, in AUD. Authored.", ["bookings goal", "revenue target", "quota"])),
            ("note", ("Reminder that the target is authored for the demo.", ["comment"])),
            ("is_authored_target", ("1 on every row: the targets are authored, not real.", ["authored flag"])),
            ASOF])),
    "calendar": dict(
        desc="Utility date spine: one row per week (Monday to Sunday) for 2026, used by the Magic ETL flow that builds the weekly pipeline snapshot. " + FICT + "Authored for the demo.",
        cols=dict([
            ("week_start", ("Monday that starts the week.", ["week", "date"])),
            ("week_end", ("Sunday that ends the week.", ["week ending"])),
            ("month_start", ("First day of the month containing the week start.", ["month"])),
            ("quarter", ("Calendar quarter of the week start, for example 2026-Q4.", ["period"]))])),
    "lead_ageing": dict(
        desc=FICT + "Derived from 'Salesforce - Leads (Arcadia, synthetic export)': each webinar lead with days since it was created at 21 Dec 2026 and whether anyone has called yet. Four leads are still 'Open - Not Contacted', the oldest for 103 days. " + AUTH.strip(),
        cols=dict([
            ("lead_id", ("Salesforce lead id.", ["id"])),
            ("lead_name", ("Lead's name.", ["name", "contact"])),
            ("title", ("Lead's job title.", ["role"])),
            ("account_name", ("Company the lead works for.", ["account", "company"])),
            ("status", ("Salesforce lead status, for example Open - Not Contacted.", ["lead status"])),
            ("is_new_logo", ("1 when the company is not an existing customer.", ["new customer", "new logo"])),
            ("created_date", ("Date the lead was created in Salesforce.", ["created"])),
            ("days_since_created", ("Days from the created date to the as-of date.", ["age", "days waiting"])),
            ("is_waiting_for_first_call", ("1 when the status is Open - Not Contacted: nobody has called yet.", ["uncontacted", "not contacted"])),
            ("colleague_already_being_worked", ("1 when another lead at the same company is being worked, 0 when the company has no contact in progress.", ["account being worked"])),
            ASOF])),
}

D_ETL = "Derived in Magic ETL from the authored synthetic datasets in this Beacon workspace (disclosed synthetic data, Arcadia Software is fictional). "
META["etl_weekly"] = dict(
    title="Beacon - Weekly pipeline snapshot by stage",
    desc=D_ETL + "One row per week (Monday) per stage: pipeline value and number of opportunities in that stage on that Monday, from the first opportunity (week of 3 Aug 2026) to 21 Dec 2026. At 21 Dec it equals the Salesforce export stage table: stalled $790,000, negotiation $1,170,000, proposal $310,000, closed won $275,000, closed lost $410,000. Rebuilt by running the Magic ETL flow of the same name.",
    cols=dict([
        ("week_start", ("Monday the snapshot is taken on.", ["week", "date"])),
        ("stage", ("Stage the opportunities were in on that Monday: qualified, proposal, negotiation, stalled, closed_won or closed_lost.", ["deal stage"])),
        ("pipeline_aud", ("Value in AUD of the opportunities in that stage on that Monday.", ["pipeline", "value", "amount"])),
        ("deals", ("Number of opportunities in that stage on that Monday.", ["opportunities", "deal count"]))]))
META["etl_credit"] = dict(
    title="Beacon - Pipeline credit by attribution model",
    desc=D_ETL + "One row per campaign per attribution model (First touch, Last touch, Even split): pipeline credited in AUD and the touches credited. Each model credits the same $2,955,000 in total. Last touch equals the Salesforce export last-touch campaign pipeline (CMP-001 $1,200,000; CMP-006 $690,000; CMP-010 $480,000; CMP-003 $310,000; CMP-004 $275,000). Attribution models are simplifications; this is not a statement of what caused a deal to close. Rebuilt by running the Magic ETL flow of the same name.",
    cols=dict([
        ("campaign_id", ("Campaign code, for example CMP-001.", ["campaign code"])),
        ("campaign_name", ("Campaign name.", ["campaign", "programme"])),
        ("attribution_model", ("How credit was given: First touch (the campaign that first reached the account), Last touch (the last campaign before the opportunity was created or closed) or Even split (equal share across every marketing touch on the deal).", ["model", "attribution"])),
        ("pipeline_credit_aud", ("Opportunity value in AUD credited to the campaign under the model. Even split credits fractions of a deal.", ["credit", "pipeline credited", "attributed pipeline"])),
        ("touches_credited", ("Number of touches that earned the credit: one per deal for first and last touch, every marketing touch for even split.", ["touches"]))]))
