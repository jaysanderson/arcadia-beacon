"""Replay every captured model-output shape through the server sanitiser. Run: .venv/bin/python apps/covenant/tests/test_clean.py"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import clean

T = pathlib.Path(__file__).parent
bad = 0
def check(ok, msg):
    global bad
    print(("PASS " if ok else "FAIL ") + msg)
    bad += 0 if ok else 1

for fx in json.loads((T / "fixtures_paths.json").read_text()):
    raw, n = fx["raw"], fx["name"]
    drop = clean.scrub(raw)
    tok = clean.scrub(raw, tokens=True)
    if fx.get("unchanged"):
        check(drop == raw and tok == raw, f"{n}: left alone")
        continue
    check(not clean.has_path(drop) and not re.search(r"projects/|resource_id|chunk_id\)", drop), f"{n}: drop mode path-free")
    check(not clean.has_path(tok) and "projects/" not in tok, f"{n}: token mode path-free")
    if fx.get("rid"):
        check(f"[resource-{fx['rid']}" in tok, f"{n}: resolved to a resource token")
    if fx.get("label"):
        check(f"[source: {fx['label']}" in tok, f"{n}: label kept as a source token")
    if fx["tokens"] == 0 and not fx.get("rid"):
        check("[source" not in tok and "resource-" not in tok, f"{n}: unresolvable span dropped silently")
    # streaming: every prefix, in both modes, must be path-free (nothing leaks mid-stream)
    leaks = [i for i in range(len(raw) + 1) if re.search(r"projects/|\]\(\s*/|\(/p|resource_id|dataset_id", clean.scrub(raw[:i], tokens=True, partial=True))]
    check(not leaks, f"{n}: no prefix leaks while streaming ({len(raw)+1} prefixes)")
    # offsets: mapped spans must still land on the same words
    out, mp = clean.scrub_mapped(raw)
    k = raw.find("Next.") if "Next." in raw else raw.find(" end")
    if k != -1:
        check(out[mp(k):mp(k) + 5] == raw[k:k + 5].replace("\n", "\n"), f"{n}: span offset maps to the same text")

# reference-style documents
files = {"gainscoinc01212010ex1041sponsorshipagreement": "resource-aaa", "federatedgovernmentincomesecuritiesinc04282020ex99servagreeservicesagreement": "resource-bbb"}
doc = "Text [[1](#reference-1)] and [[2](#reference-2)] and [[3](#reference-3)].\n\n## References\n\n::: {#reference-1}\n1. *GAINSCOINC_01_21_2010-EX-10.41-SPONSORSHIP_AGREEMENT.txt*.\n:::\n\n::: {#reference-2}\n2. *FEDERATEDGOVERNMENTINCOMESECURITIESINC_04_28_2020-EX-99.SERV_AGREE-SERVICES_AGRE.txt*.\n:::\n\n::: {#reference-3}\n3. *Mystery_Document_That_Does_Not_Exist_Anywhere_At_All.txt*.\n:::\n"
out = clean.canon_doc(doc, files)
check("[resource-aaa]" in out and "[resource-bbb]" in out, "refs: truncated and exact filenames resolve to badge tokens")
check("(3)" in out and "#reference" not in out and "::: " not in out, "refs: unresolved marker is plain text, no dead badge or div syntax left")
check("## References" in out and "3. Mystery_Document" in out and "GAINSCOINC" not in out, "refs: only the unresolved entry stays as a plain numbered reference")
out2 = clean.canon_doc("Fine [resource-aaa, chunk_id: 2] text.\n", files)
check(out2 == "Fine [resource-aaa, chunk_id: 2] text.\n", "refs: documents without ref-style are untouched")
_m = clean.canon_doc("Para [resource-5a67b684e206533c0d40c7c2410250e8 chunk_id 2, resource-e87d340a79eb03f76b67077a1f24530a chunk_id 4]\n\n---JSON_METADATA\n{\"citations\": [\"/projects/x/resources/resource-aa?chunk=2\"], \"claims\": [\"c\"]}\n---\n\n## Next\nText\n", {})
assert "JSON_METADATA" not in _m and "claims" not in _m and "/projects" not in _m, _m
assert "chunk_id: 2" in _m and "## Next" in _m, _m
print("PASS meta: JSON_METADATA block removed, colonless chunk ids normalised, later sections kept")

print("\nFAILED" if bad else "\nALL PASS", bad)
sys.exit(1 if bad else 0)
