"""Deterministic extractor over the staged unstructured corpus (call transcripts, the webinar session transcript, campaign emails
and ad copy). Plain keyword rules, no model call, no randomness: the same files always give the same rows.

PRE-INGEST WORKAROUND (GM permission, hard rule 3, 22 Dec 2026): the Progress Data Platform December ingest quota is exhausted, so
these facts are read straight from the staged corpus files instead of from a platform insight run. The content and the facts are
real reads of the files; only the provenance label is simulated. Every row carries PROVENANCE, which flips to the real run id
once the corpus is ingested and the insight agent has run (see the WORKAROUND register in the Beacon runbook).
"""
from __future__ import annotations

import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parents[2] / "content/research/marketing-intelligence-studio-2026-12-18/build/corpus"
PROVENANCE = "derived from staged corpus (pre-ingest workaround, Dec 2026)"
EXTRACTOR = "flagship_extract v1"

THEME_RULES = [  # theme key matches the content coverage themes; first column is the keyword rule
    ("pricing", r"\b(pric\w*|per-seat|seats?|licen[cs]\w*|flat[- ]rate|discount\w*|commercial\w*|cheaper|invoice|budget)\b"),
    ("compliance_reporting", r"\b(compliance|audit\w*|regulator\w*|regulatory|evidence (pack|export)s?)\b"),
    ("platform_comparison", r"\b(Corvexa|bake-off|trialled|compared|versus|competitor\w*)\b"),
    ("remote_operations", r"\b(remote|satellite|cellular|backhaul|link quality|sites?)\b"),
    ("implementation_speed", r"\b(onboard\w*|go-live|implementation|rollout|deploy\w*)\b"),
    ("reference_stories", r"\b(reference call|case stud(y|ies)|customer stor(y|ies)|referenc\w+)\b"),
]
THEME_RE = [(k, re.compile(rx, re.I)) for k, rx in THEME_RULES]

TOPIC_RULES = [  # webinar transcript segment topics
    ("licensing_and_pricing", r"\b(licen[cs]\w*|seats?|viewer tier|per-seat|pricing)\b"),
    ("launch_edge_telemetry", r"\b(Edge Telemetry|launch\w*|announcement)\b"),
    ("remote_links_and_buffering", r"\b(buffer\w*|backfill\w*|link\b|satellite|cellular|source-true)\b"),
    ("ingest_cost_and_filtering", r"\b(ingest volume|filter\w*|sixty-two per cent)\b"),
    ("integration", r"\b(agents?|OTLP|Prometheus|syslog|rip-and-replace)\b"),
    ("onboarding", r"\b(onboard\w*|first site|per site)\b"),
    ("content_logistics", r"\b(replay|recording|checklist|starter pack)\b"),
]
TOPIC_RE = [(k, re.compile(rx, re.I)) for k, rx in TOPIC_RULES]


def _text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _split_header(txt: str):
    head, _, body = txt.partition("\n---\n")
    meta = {}
    for line in head.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, body


def _sentences(t: str):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", t.replace("\n", " ")) if s.strip()]


def call_evidence(opps: dict[str, int]) -> list[dict]:
    files = sorted((CORPUS / "transcripts").glob("*.txt")) + sorted((CORPUS / "webinar/docs").glob("CALL-*.txt"))
    rows = []
    n = 0
    for p in files:
        meta, body = _split_header(_text(p))
        atts = meta.get("Attendees", "")
        side = {}
        buyer_company = None
        for m in re.finditer(r"([^,(]+?) \(([^)]*)\)", atts):
            name, role = m.group(1).strip(), m.group(2)
            side[name] = "Arcadia" if role.startswith("Arcadia") else "buyer"
            if side[name] == "buyer" and "," in role:
                buyer_company = buyer_company or role.split(",")[0].strip()
        account = meta.get("Account") or buyer_company or ""
        opp = re.search(r"(OPP-\d+)", meta.get("Opportunity", ""))
        opp_id = opp.group(1) if opp else ""
        turn = 0
        for para in re.split(r"\n\s*\n", body.strip()):
            m = re.match(r"([A-Z][\w.' -]+?): (.+)", para.strip(), re.S)
            if not m:
                continue
            turn += 1
            speaker, said = m.group(1).strip(), m.group(2)
            for sent in _sentences(said):
                hit = {}
                for theme, rx in THEME_RE:
                    mm = rx.search(sent)
                    if mm:
                        hit[theme] = mm.group(0)
                for theme, term in hit.items():
                    n += 1
                    rows.append({
                        "evidence_id": f"CE-{n:03d}",
                        "call_date": meta.get("Date", ""),
                        "account_name": account,
                        "opp_id": opp_id,
                        "call_type": meta.get("Call type", ""),
                        "source_file": p.name,
                        "turn_number": turn,
                        "speaker": speaker,
                        "speaker_side": side.get(speaker, "unknown"),
                        "theme": theme,
                        "matched_term": term.lower(),
                        "statement": sent,
                        "mentions_corvexa": 1 if re.search(r"Corvexa", sent) else 0,
                        "opp_amount_aud": opps.get(opp_id),
                        "provenance": PROVENANCE,
                        "extractor_version": EXTRACTOR,
                    })
    return rows


def _questions_s1() -> list[tuple[str, float]]:
    import csv
    with (CORPUS / "webinar/tables/webinar_questions.csv").open(encoding="utf-8") as f:
        return [(r["question_id"], float(r["ts_min"])) for r in csv.DictReader(f) if r["session_id"] == "WBN-S1"]


def webinar_segments() -> list[dict]:
    p = CORPUS / "webinar/docs/TRANSCRIPT-WBN-S1-telemetry-foundations.txt"
    meta, body = _split_header(_text(p))
    note = ""
    if "\n---\n" in body:
        body, _, note = body.partition("\n---\n")
    superseded = set(re.findall(r"(\d\d:\d\d)", note.split("predate")[0])) if "predate" in note else set()
    blocks = re.findall(r"\[(\d\d):(\d\d)\] ([^\n:]+): (.*?)(?=\n\n\[|\Z)", body, re.S)
    rows = []
    qa_started = False
    for i, (mm, ss, speaker, said) in enumerate(blocks):
        said = " ".join(said.split())
        if speaker.startswith("END"):
            continue
        start = int(mm) + int(ss) / 60
        nxt = blocks[i + 1] if i + 1 < len(blocks) else None
        end = int(nxt[0]) + int(nxt[1]) / 60 if nxt else 45.0
        if re.search(r"Q&A panel went vertical|get into it", said):
            qa_started = True
        topics = [k for k, rx in TOPIC_RE if rx.search(said)]
        topic = topics[0] if topics else "presentation_other"
        rows.append({
            "segment_id": f"SEG-S1-{len(rows) + 1:02d}",
            "session_id": "WBN-S1",
            "session_date": meta.get("Date", "")[:10],
            "start_min": round(start, 2),
            "end_min": round(end, 2),
            "speaker": speaker,
            "section": "Q&A" if qa_started else "presentation",
            "topic": topic,
            "statement": said,
            "answer_superseded_by_q4_pricing_update": 1 if f"{mm}:{ss}" in superseded else 0,
            "source_file": p.name,
            "question_id": "",
            "provenance": PROVENANCE,
            "extractor_version": EXTRACTOR,
        })
    for q, ts in _questions_s1():
        near = min((r for r in rows if r["section"] == "Q&A"), key=lambda r: abs(r["start_min"] - ts))
        if abs(near["start_min"] - ts) <= 0.3 and not near["question_id"]:
            near["question_id"] = q
    return rows


def email_facts() -> list[dict]:
    rows = []
    n = 0
    for p in sorted((CORPUS / "webinar/docs").glob("EMAIL-*.txt")):
        meta, body = _split_header(_text(p))
        send = re.search(r"Send date: (\d{4}-\d{2}-\d{2})\. Audience: ([^()]*)\(([\d,]+) recipients\)", meta.get("Send date", "") and f"Send date: {meta['Send date']}") if False else re.search(
            r"Send date: (\d{4}-\d{2}-\d{2})\. Audience: (.*?) \(([\d,]+) recipients\)", _text(p).replace("\n", " "))
        subject = re.search(r"^Subject: (.*)$", body, re.M)
        text = re.sub(r"\s+", " ", body)
        n += 1
        rows.append({
            "email_id": f"EML-{n:02d}",
            "source_file": p.name,
            "send_date": send.group(1) if send else "",
            "audience": send.group(2).strip() if send else "",
            "recipients": int(send.group(3).replace(",", "")) if send else None,
            "subject": subject.group(1).strip() if subject else "",
            "word_count": len(text.split()),
            "remote_operations_mentions": len(re.findall(r"\bremote\b", text, re.I)),
            "generic_platform_phrases": len(re.findall(r"modern platform|consolidate monitoring tools|reduce alert noise|every stakeholder", text, re.I)),
            "mentions_pricing": 1 if re.search(r"pric|licen[cs]", text, re.I) else 0,
            "flagged_generic_copy": 1 if re.search(r"generic product copy", _text(p)) else 0,
            "provenance": PROVENANCE,
            "extractor_version": EXTRACTOR,
        })
    return rows


def ad_variants() -> list[dict]:
    p = CORPUS / "webinar/docs/ADS-WBN-copy-set.txt"
    _, body = _split_header(_text(p))
    rows = []
    for block in re.split(r"\n\n(?=[A-Z][A-Z ]+ - )", body.strip()):
        m = re.match(r"([A-Z][A-Z ]+) - ([^\n]*)", block)
        if not m:
            continue
        head = m.group(2)
        hl = re.search(r"Headline: (.*)", block)
        bd = re.search(r"Body: (.*?)(?:\nCTA:|\Z)", block, re.S)
        cta = re.search(r"CTA: (.*)", block)
        if not hl:
            hs = re.search(r"Headlines[^\n]*:\n((?:- .*\n?)+)", block)
            hl = re.match(r"(.*)", " | ".join(x[2:].strip() for x in hs.group(1).strip().splitlines())) if hs else None
            ds_ = re.search(r"Descriptions:\n((?:- .*\n?)+)", block)
            bd = re.match(r"(.*)", " ".join(x[2:].strip() for x in ds_.group(1).strip().splitlines()), re.S) if ds_ else None
            cta = re.match(r"(.*)", "Final URL: " + re.search(r"Final URL: (.*)", block).group(1)) if re.search(r"Final URL", block) else None
        variant = re.search(r"VARIANT ([A-Z])", block)
        rows.append({
            "variant_id": f"ADV-{len(rows) + 1:02d}",
            "platform": "LinkedIn" if m.group(1).startswith("LINKEDIN") else "Google search",
            "variant": variant.group(1) if variant else "RSA",
            "flight": head.strip(),
            "headline": hl.group(1).strip() if hl else "",
            "body": " ".join(bd.group(1).split()) if bd else "",
            "cta": cta.group(1).strip() if cta else "",
            "remote_estates_angle": 1 if re.search(r"remote|estates?\b", block, re.I) else 0,
            "source_file": p.name,
            "provenance": PROVENANCE,
            "extractor_version": EXTRACTOR,
        })
    return rows


if __name__ == "__main__":
    for name, fn in (("call_evidence", lambda: call_evidence({})), ("segments", webinar_segments), ("emails", email_facts), ("ads", ad_variants)):
        r = fn()
        print(name, len(r))
        for x in r[:3]:
            print("  ", {k: (str(v)[:60]) for k, v in x.items()})
