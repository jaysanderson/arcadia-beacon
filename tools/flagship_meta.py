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

WORK = ("PRE-INGEST WORKAROUND (22 Dec 2026): the platform ingest quota is exhausted, so these facts are read straight from the staged corpus files by a seeded extractor, not from a platform insight run. "
        "The facts are real reads of the files; only the provenance label is a placeholder. Each row's provenance becomes the real insight run id after the January 2027 ingest, when this dataset is replaced in place. ")
PROV = ("provenance", ("Where the row came from: 'derived from staged corpus (pre-ingest workaround, Dec 2026)' today; becomes the platform insight run id after the January 2027 ingest.", ["lineage", "source of the fact"]))
EXT = ("extractor_version", ("Version of the extractor script that produced the row.", ["extractor"]))
META["web_daily"] = dict(
    desc=FICT + AUTH + "Daily website sessions by channel, landing page, device, visitor type and time of day, 2026. Rolls up exactly to 'Beacon - Weekly web sessions by channel (2026)': every week and channel adds back to the same sessions, engaged sessions and conversions, including the six rows from the corpus web analytics file. Rows with no sessions are not stored.",
    cols=dict([
        ("session_date", ("Day of the visits.", ["date", "day"])),
        ("week_start", ("Monday that starts the week the day belongs to; matches the weekly dataset.", ["week"])),
        ("day_of_week", ("Day name.", ["weekday"])),
        ("channel", ("Traffic channel: email, organic search, paid social, paid search or direct.", ["source", "medium"])),
        ("session_campaign", ("Campaign tag on the visits.", ["utm campaign", "campaign"])),
        ("landing_page", ("First page of the visit.", ["page", "landing url"])),
        ("device", ("desktop, mobile or tablet.", ["device type"])),
        ("visitor_type", ("new or returning visitor.", ["new vs returning"])),
        ("daypart", ("business hours (7am to 6pm) or out of hours.", ["time of day"])),
        ("sessions", ("Number of visits in the cell.", ["visits", "traffic"])),
        ("engaged_sessions", ("Visits that lasted over ten seconds or had a conversion or a second page view.", ["engaged visits"])),
        ("conversions", ("Conversion events such as a demo request.", ["leads", "goal completions"]))]))
META["web_fy25"] = dict(
    desc=FICT + "Authored prior-year (2025) weekly sessions by channel, same shape as the 2026 weekly dataset, so year-on-year and seasonality views can be built. Outside the locked FY26 canon: it has the same January and December seasonality, and none of the 2026 events (no Field Day, no pricing email, no telemetry blog launch). Staged for Progress Data Platform ingest at the January 2027 reset; not a live platform read today.",
    cols=dict([
        ("week_start", ("Monday that starts the 2025 reporting week.", ["week", "date"])),
        ("channel", ("Traffic channel.", ["source", "medium"])),
        ("session_campaign", ("Campaign tag on the visits.", ["utm campaign"])),
        ("landing_page", ("First page of the visit.", ["page"])),
        ("sessions", ("Number of visits. Authored.", ["visits", "traffic"])),
        ("engaged_sessions", ("Engaged visits. Authored.", ["engaged visits"])),
        ("conversions", ("Conversion events. Authored.", ["leads", "goal completions"])),
        ("avg_engagement_time_sec", ("Average engaged time per visit, in seconds. Authored.", ["engagement time"]))]))
META["registrations"] = dict(
    desc=FICT + AUTH + "One row per webinar registration across the three sessions: 520, 470 and 490 registrations (1,480), of which 210, 190 and 198 attended live (598). Roll-ups equal the corpus: registrations per promotion equal the promotions table, average live watch minutes per session equal the sessions table (31, 24 and 29), and replay views to 30 Oct equal 410, 265 and 237. The 24 named people from the attendance table appear with their real watch minutes and replays; everyone else is an anonymous synthetic registrant.",
    cols=dict([
        ("registration_id", ("Unique registration code.", ["id"])),
        ("session_id", ("Webinar session: WBN-S1 (12 Aug), WBN-S2 (9 Sep) or WBN-S3 (21 Oct).", ["session"])),
        ("registered_date", ("Date the person registered for the session.", ["registration date", "signed up"])),
        ("promo_id", ("Promotion that the registration is attributed to, matching the promotions table.", ["promotion", "source id"])),
        ("promo_source_type", ("Kind of promotion: abm_linkedin, abm_email, email, linkedin_ads, google_search_ads, partner_newsletter or organic_direct.", ["channel", "source"])),
        ("industry", ("Registrant's industry. Authored for anonymous registrants.", ["sector"])),
        ("seniority", ("Practitioner, Manager or Director or above. Authored for anonymous registrants.", ["level"])),
        ("is_abm_target", ("1 when the registrant is from an ABM target account.", ["target account"])),
        ("is_named_contact", ("1 when the registrant is one of the 24 named people in the corpus attendance table.", ["named"])),
        ("contact_name", ("Name for named contacts, blank for anonymous registrants.", ["name"])),
        ("account_name", ("Company for named contacts, blank for anonymous registrants.", ["account", "company"])),
        ("attended_live", ("1 when the person attended the session live.", ["attended"])),
        ("watch_min", ("Minutes watched live (0 when they did not attend live).", ["minutes watched", "watch time"])),
        ("replay_views_to_30oct", ("Replay views by this registration up to 30 Oct 2026.", ["replays"])),
        ASOF]))
META["daily_events"] = dict(
    desc=FICT + AUTH + "Daily delivery and response events by campaign: webinar promotion sends, opens, clicks and registrations (totals equal the promotions table; registrations per day equal the registration rows), paid-media impressions and clicks for CMP-003 (182,000 impressions, 2,310 clicks) and CMP-005 (74,000, 3,900), and the eight Tuesday waves that deliver the 98,000 CMP-001 emails. Cost for the webinar promotions is booked on the flight start date so every month equals the budget actuals; CMP-003 and CMP-005 cost is spread across days and sums to the monthly budget actuals.",
    cols=dict([
        ("event_date", ("Day of the events.", ["date", "day"])),
        ("campaign_id", ("Campaign code.", ["campaign code"])),
        ("promo_id", ("Webinar promotion code, blank for other campaigns.", ["promotion"])),
        ("channel", ("Delivery channel: email, abm_email, abm_linkedin, linkedin_ads, google_search_ads, partner_newsletter, organic_direct or email_platform.", ["source"])),
        ("activity", ("Promotion or campaign name.", ["promotion name"])),
        ("sends_or_impressions", ("Emails sent or ad impressions on the day.", ["sends", "impressions", "reach"])),
        ("opens", ("Email opens on the day. Blank where not measured.", ["opened"])),
        ("clicks", ("Clicks on the day. Blank where not measured.", ["click throughs"])),
        ("cost_aud", ("Cost in AUD booked on the day.", ["spend", "cost"])),
        ("registrations", ("Webinar registrations on the day, equal to the registration rows.", ["signups"])),
        ASOF]))
META["call_evidence"] = dict(
    desc=FICT + WORK + "One row per theme per sentence in the nine recorded sales calls (10 Nov to 9 Dec 2026): the sentence verbatim, who said it, which side they are on, and the buyer theme a plain keyword rule matched (pricing, compliance reporting, platform comparison, remote operations, implementation speed, reference stories). Themes match the content coverage dataset, so the words can be set against the number of content assets that answer each theme. A keyword match shows what was said, not what caused a deal to stall.",
    cols=dict([
        ("evidence_id", ("Unique evidence code.", ["id"])),
        ("call_date", ("Date of the recorded call.", ["date"])),
        ("account_name", ("Customer account on the call.", ["account", "customer"])),
        ("opp_id", ("Opportunity the call belongs to. Blank for the Marrowgate discovery call, which has no opportunity yet.", ["opportunity id", "deal id"])),
        ("call_type", ("Type of call, from the transcript header.", ["call"])),
        ("source_file", ("Transcript file the sentence was read from.", ["file", "document"])),
        ("turn_number", ("Position of the speaker's turn in the call.", ["turn"])),
        ("speaker", ("Person speaking.", ["who said it"])),
        ("speaker_side", ("buyer or Arcadia.", ["side"])),
        ("theme", ("Buyer theme matched by the keyword rule, using the same keys as the content coverage dataset.", ["topic", "subject"])),
        ("matched_term", ("The word or phrase that matched.", ["keyword"])),
        ("statement", ("The sentence, verbatim from the transcript.", ["quote", "what was said"])),
        ("mentions_corvexa", ("1 when the sentence names the competitor Corvexa.", ["competitor mention"])),
        ("opp_amount_aud", ("Value of the opportunity in AUD. Repeats for every sentence on the deal, so count each deal once before summing.", ["deal value", "pipeline"])),
        PROV, EXT]))
META["webinar_segments"] = dict(
    desc=FICT + WORK + "Session 1 of the observability webinar series (12 Aug 2026) cut into 23 timed segments, each with its speaker, section (presentation or Q&A), topic matched by a keyword rule and the words said. Segments with a question from the Q&A table carry its question id. The licensing answers at 37:15 and 39:40 are flagged as superseded by the Q4 pricing update, as recorded in the field marketing note of 30 Oct; the on-demand recording still carries the original wording.",
    cols=dict([
        ("segment_id", ("Unique segment code.", ["id"])),
        ("session_id", ("Webinar session. Only session 1 has a transcript.", ["session"])),
        ("session_date", ("Date of the live session.", ["date"])),
        ("start_min", ("Minute of the session the segment starts.", ["start"])),
        ("end_min", ("Minute the segment ends.", ["end"])),
        ("speaker", ("Presenter or host speaking.", ["who"])),
        ("section", ("presentation or Q&A.", ["part"])),
        ("topic", ("Topic matched by keyword: licensing_and_pricing, launch_edge_telemetry, remote_links_and_buffering, ingest_cost_and_filtering, integration, onboarding, content_logistics or presentation_other.", ["subject"])),
        ("statement", ("What was said, verbatim.", ["words", "transcript"])),
        ("answer_superseded_by_q4_pricing_update", ("1 when the licensing answer in the segment predates the Q4 pricing update.", ["out of date answer", "stale answer"])),
        ("source_file", ("Transcript file.", ["file"])),
        ("question_id", ("Id of the Q&A table question asked at this point, where one lines up within 18 seconds. Blank otherwise.", ["question"])),
        PROV, EXT]))
META["email_facts"] = dict(
    desc=FICT + WORK + "Facts read from the four campaign emails (three invites and the post-series nurture): send date, audience, recipients, subject, length, how often the remote-estates angle is mentioned, how much generic platform copy it uses, and whether the series wrap flagged it as generic. Join to the daily events dataset on send date to set the words beside the opens and clicks.",
    cols=dict([
        ("email_id", ("Unique email code.", ["id"])),
        ("source_file", ("Email file.", ["file"])),
        ("send_date", ("Date the email was sent.", ["sent", "date"])),
        ("audience", ("Who it went to.", ["list"])),
        ("recipients", ("Number of recipients.", ["sends", "audience size"])),
        ("subject", ("Subject line.", ["headline"])),
        ("word_count", ("Words in the body.", ["length"])),
        ("remote_operations_mentions", ("Times the email says 'remote'.", ["remote angle"])),
        ("generic_platform_phrases", ("Count of generic product phrases such as 'modern platform' and 'reduce alert noise'.", ["generic copy"])),
        ("mentions_pricing", ("1 when the email mentions price or licence.", ["pricing"])),
        ("flagged_generic_copy", ("1 when the series wrap flagged the email as reusing generic product copy.", ["flagged"])),
        PROV, EXT]))
META["ad_variants"] = dict(
    desc=FICT + WORK + "The four paid-promotion copy variants for the webinar series (three LinkedIn variants and one Google responsive search ad): headline, body, call to action and whether the remote-estates angle is used. Performance exists only per flight in the promotions table, not per variant.",
    cols=dict([
        ("variant_id", ("Unique variant code.", ["id"])),
        ("platform", ("LinkedIn or Google search.", ["network"])),
        ("variant", ("Variant letter or RSA for the responsive search ad.", ["version"])),
        ("flight", ("Flight the variant ran in.", ["flight description"])),
        ("headline", ("Headline copy. Several headlines are joined with a bar for the search ad.", ["title"])),
        ("body", ("Body copy.", ["text", "description"])),
        ("cta", ("Call to action, or the landing page for the search ad.", ["call to action"])),
        ("remote_estates_angle", ("1 when the copy uses the remote-estates angle.", ["remote angle"])),
        ("source_file", ("Ad copy file.", ["file"])),
        PROV, EXT]))

META["etl_deal_evidence"] = dict(
    title="Beacon - Deal evidence by buyer theme (words, pipeline and content coverage)",
    desc=D_ETL + "One row per deal per buyer theme: buyer statements on the theme (read from the call transcripts by keyword rule), the deal's current stage and value, Corvexa mentions, and how many of the six content assets answer the theme. A deal appears once per theme it raised, so sum pipeline only within one theme. Co-occurrence only. Call evidence is under the pre-ingest workaround until the January 2027 ingest.",
    cols=dict([
        ("deal_id", ("Opportunity code.", ["opportunity id", "opp id"])),
        ("buyer_theme", ("Theme the buyers talked about: pricing, compliance_reporting, platform_comparison, remote_operations, implementation_speed or reference_stories.", ["theme", "topic"])),
        ("buyer_statements", ("Number of buyer sentences on the theme. Three or more is a theme the buyer returned to; one or two is usually incidental.", ["statements", "mentions"])),
        ("corvexa_mentions", ("Buyer sentences on the theme that name Corvexa.", ["competitor mentions"])),
        ("opp_id", ("Opportunity code, repeated from the deal side of the join.", ["deal id"])),
        ("account_name", ("Customer account.", ["account", "customer"])),
        ("stage", ("Current stage of the deal: qualified, proposal, negotiation, stalled, closed_won or closed_lost.", ["deal stage"])),
        ("pipeline_aud", ("Deal value in AUD. Repeats for each theme the deal raised.", ["value", "amount"])),
        ("coverage_theme", ("Content theme key, repeated from the coverage side of the join.", ["theme"])),
        ("assets_answering", ("How many of the six content assets answer the theme.", ["content coverage", "assets that answer"])),
        ("assets_total", ("Number of content assets considered: 6.", ["asset count"]))]))
META["etl_questions"] = dict(
    title="Beacon - Webinar questions by theme (with the content that answers them)",
    desc=D_ETL + "One row per question theme: questions asked across the three sessions, how many were not answered live, and how many of the six content assets answer the matching theme. licensing_read_only and pricing_per_seat map to pricing, remote_telemetry to remote operations, deployment to implementation speed and integration to platform comparison; other themes have no matching content theme.",
    cols=dict([
        ("theme", ("Question theme from the webinar Q&A table.", ["question topic"])),
        ("content_theme", ("Content theme the question theme maps to, or 'no matching content theme'.", ["matching theme"])),
        ("questions", ("Questions asked on the theme.", ["question count"])),
        ("not_answered_live_count", ("Questions on the theme that were not answered live.", ["unanswered"])),
        ("coverage_theme", ("Content theme key from the coverage side of the join. Blank when no theme matches.", ["theme"])),
        ("assets_answering", ("How many of the six content assets answer the matching theme. Blank when no theme matches.", ["content coverage"])),
        ("assets_total", ("Number of content assets considered: 6. Blank when no theme matches.", ["asset count"]))]))
META["etl_replay"] = dict(
    title="Beacon - Superseded licensing answers heard on replay, pricing page visits and deal",
    desc=D_ETL + "One row per account that replayed session 1: how many superseded licensing answers its replay window covered (segment times from the session transcript, replay join and leave minutes from attendance), pricing page visits after the series, and the account's current deal where it has one. Co-occurrence only. The transcript source is under the pre-ingest workaround until the January 2027 ingest.",
    cols=dict([
        ("acct", ("Account that replayed session 1.", ["account", "customer"])),
        ("superseded_answers_heard", ("Licensing answers superseded by the Q4 pricing update that the account's replay watching covered (of 2).", ["stale answers heard"])),
        ("replay_viewers", ("Replay viewings by the account that covered at least one superseded answer.", ["viewers"])),
        ("pricing_acct", ("Account key from the pricing visits side of the join.", ["account"])),
        ("pricing_page_visits", ("Visits to the pricing page after the series. Blank when none.", ["pricing visits"])),
        ("last_pricing_visit", ("Date of the latest pricing page visit.", ["last visit"])),
        ("account_name", ("Account key from the deal side of the join. Blank when the account has no deal.", ["account"])),
        ("stage", ("Current deal stage. Blank when no deal.", ["deal stage"])),
        ("deal_value_aud", ("Current deal value in AUD. Blank when no deal.", ["value", "pipeline"])),
        ("objection_theme_on_deal", ("Main objection recorded on the deal.", ["objection"]))]))

META["etl_monthly"] = dict(
    title="Beacon - Monthly spend and pipeline created",
    desc=D_ETL + "One row per month of 2026: marketing spend (plan and actual, seven campaigns) and pipeline created from the opportunity stage history. Pipeline created is $410,000 in July, $465,000 in August, $2,080,000 in September and $0 in October, November and December, while spend carried on ($69,500 in Q4). Months with no spend or pipeline show zero.",
    cols=dict([
        ("month_first", ("First day of the month.", ["month"])),
        ("month_key", ("Month as text, year then month, for example 2026-09.", ["month"])),
        ("quarter", ("Calendar quarter, for example 2026-Q3.", ["quarter"])),
        ("spend_actual_aud", ("Actual marketing spend in the month, AUD, across the seven campaigns.", ["spend", "marketing spend"])),
        ("spend_plan_aud", ("Planned marketing spend in the month, AUD.", ["plan", "budget"])),
        ("pipeline_created_aud", ("Value of opportunities created in the month, AUD, from the stage history.", ["pipeline created", "new pipeline"])),
        ("opps_created", ("Number of opportunities created in the month.", ["new opportunities"]))]))
META["etl_coverage"] = dict(
    title="Beacon - Pipeline coverage of the Q1 2027 target",
    desc=D_ETL + "One row: open pipeline at 21 Dec 2026, the stalled part, the authored Q1 2027 bookings target ($750,000, an authored synthetic figure and not an Arcadia plan) and coverage with and without the stalled deals.",
    cols=dict([
        ("quarter", ("Target quarter: 2027-Q1.", ["quarter"])),
        ("open_pipeline_aud", ("Open pipeline at 21 Dec 2026, AUD: every stage except closed won and closed lost.", ["open pipeline"])),
        ("stalled_aud", ("Part of the open pipeline in stalled deals, AUD.", ["stalled pipeline"])),
        ("healthy_open_aud", ("Open pipeline that is not stalled, AUD.", ["healthy pipeline"])),
        ("bookings_target_aud", ("Authored Q1 2027 bookings target, AUD. Synthetic.", ["target", "quota"])),
        ("coverage_x", ("Open pipeline divided by the target, as a multiple.", ["coverage"])),
        ("coverage_ex_stalled_x", ("Open pipeline without the stalled deals divided by the target.", ["coverage without stalled"]))]))
META["etl_risk"] = dict(
    title="Beacon - Deals and the at-risk rule",
    desc=D_ETL + "One row per opportunity with a plain rule applied: At risk means open, silent for more than 30 days and expected to close within 100 days. A rule, not a prediction or a score. Closed deals are labelled Closed. Days are counted at 21 Dec 2026.",
    cols=dict([
        ("opp_id", ("Opportunity id.", ["opportunity"])),
        ("account_name", ("Account the opportunity belongs to.", ["account", "customer"])),
        ("opp_name", ("Opportunity name.", ["deal"])),
        ("stage", ("Current stage.", ["deal stage"])),
        ("risk_label", ("At risk, On track or Closed, by the rule in the description.", ["risk", "at risk flag"])),
        ("close_month", ("Month of the expected close, year then month.", ["close month"])),
        ("expected_close", ("Expected close date.", ["close date"])),
        ("objection_theme", ("Main objection recorded on the deal.", ["objection"])),
        ("competitor_in_deal", ("Competitor named on the deal.", ["competitor"])),
        ("last_customer_activity_date", ("Date of the last customer activity on the deal.", ["last activity"])),
        ("amount_aud", ("Deal value, AUD.", ["value", "amount"])),
        ("days_silent", ("Days since the last customer activity at 21 Dec 2026.", ["silent days"])),
        ("days_to_expected_close", ("Days from 21 Dec 2026 to the expected close.", ["days to close"]))]))
META["etl_aligned"] = dict(
    title="Beacon - Weekly web sessions, FY25 against FY26 (aligned by week)",
    desc=D_ETL + "Weekly web sessions for 2026 and the authored 2025 prior year, one row per week per channel, with 2025 weeks moved forward 364 days into aligned_week so the same week of each year lines up. Year-on-year views read this table.",
    cols=dict([
        ("week_start", ("Monday the week starts, in its own year.", ["week"])),
        ("channel", ("Traffic channel.", ["source"])),
        ("session_campaign", ("Campaign tag on the session.", ["campaign"])),
        ("landing_page", ("Landing page path.", ["page"])),
        ("sessions", ("Sessions in the week.", ["visits"])),
        ("engaged_sessions", ("Engaged sessions in the week.", ["engaged"])),
        ("conversions", ("Conversion events in the week.", ["conversions"])),
        ("avg_engagement_time_sec", ("Average engagement time in seconds.", ["engagement time"])),
        ("fiscal_year", ("FY26 for 2026 rows, FY25 for the authored prior year.", ["year"])),
        ("aligned_week", ("Week start placed in the 2026 calendar, so FY25 and FY26 weeks line up.", ["week"]))]))
META["etl_email"] = dict(
    title="Beacon - Email copy and response (invites and nurture)",
    desc=D_ETL + "One row per campaign email: subject, length, remote-estates mentions and generic platform phrases (read from the email files under the pre-ingest workaround), beside sends, opens and clicks from the daily events table. The post-series nurture was flagged as generic copy and has no engagement data in the corpus, so its rates are blank.",
    cols=dict([
        ("email_id", ("Email id.", ["email"])),
        ("source_file", ("Staged corpus file the email was read from.", ["file"])),
        ("send_date", ("Date sent.", ["sent"])),
        ("audience", ("Audience list.", ["list"])),
        ("recipients", ("Recipients per the email file.", ["list size"])),
        ("subject", ("Subject line, verbatim.", ["subject line"])),
        ("word_count", ("Words in the email body.", ["length"])),
        ("remote_operations_mentions", ("Times the remote-estates angle is mentioned.", ["remote mentions"])),
        ("generic_platform_phrases", ("Generic platform phrases counted in the copy.", ["generic copy"])),
        ("mentions_pricing", ("1 when the email mentions pricing.", ["pricing"])),
        ("flagged_generic_copy", ("1 when the email is flagged as generic copy.", ["generic"])),
        ("provenance", ("Where the values were derived from.", ["source"])),
        ("extractor_version", ("Extractor that produced the row.", ["version"])),
        ("pk", ("Promotion id from the daily events table. Blank when no engagement data.", ["promotion"])),
        ("sent", ("Sends. Blank when no engagement data.", ["sends"])),
        ("opened", ("Opens. Blank when no engagement data.", ["opens"])),
        ("clicked", ("Clicks. Blank when no engagement data.", ["clicks"])),
        ("send_day", ("Send day from the events side of the join.", ["day"])),
        ("open_rate_pct", ("Opens as a percentage of sends.", ["open rate"])),
        ("click_rate_pct", ("Clicks as a percentage of sends.", ["click rate"]))]))
META["etl_chain"] = dict(
    title="Beacon - Cross-evidence chains (words, numbers, documents and signals)",
    desc=D_ETL + "One row per link in four chains: pricing, Corvexa, compliance export and webinar engagement. Each link carries its kind (words from calls, numbers from Salesforce, documents, market signal, webinar behaviour), its source and a value, all computed from other Beacon tables. Co-occurrence only: a chain shows evidence that sits together, not that one link caused another. Words from calls and webinar content come from the pre-ingest workaround until the January 2027 ingest.",
    cols=dict([
        ("chain_id", ("The story the link belongs to: pricing, corvexa, compliance or webinar.", ["story"])),
        ("link_order", ("Position of the link in its chain.", ["order", "step"])),
        ("evidence_kind", ("Kind of evidence: words from calls, numbers from the CRM, documents, market signal, webinar behaviour or AI answers.", ["kind"])),
        ("evidence_source", ("Table or file family the evidence is read from.", ["source"])),
        ("headline", ("What the link says, in one sentence.", ["finding"])),
        ("value_label", ("The link's figure as text.", ["figure"])),
        ("value", ("The link's figure as a number: count, dollars or minutes.", ["number"]))]))
