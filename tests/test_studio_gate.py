"""Quality-gate tests for the QBR studio (run with the app's .env loaded: set -a; . ./.env; set +a)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import studio  # noqa: E402

R = ["resource-" + c * 32 for c in "abcde"]
known = set(R)
bad = 0


def check(name: str, cond: bool) -> None:
    global bad
    print(("PASS " if cond else "FAIL ") + name)
    bad += 0 if cond else 1


good = "# T\n\n## 1. A\ntext [%s, chunk_id: 1]\n## 2. B\ntext [%s, chunk_id: 2]\n## 3. C\nt [%s, chunk_id: 0]\n## 4. D\nt [%s, chunk_id: 3]\n" % (R[0], R[1], R[2], R[3])
check("good draft passes", studio.validate_doc(good, known, 4) == [])
check("missing section fails", any("of 4 planned" in p for p in studio.validate_doc(good.rsplit("## 4.", 1)[0], known, 4)))
check("plain bracket label fails", any("plain bracketed" in p for p in studio.validate_doc(good + "x [Arcadia Platform]", known, 4)))
check("unresolved source token fails", any("plain bracketed" in p for p in studio.validate_doc(good + "x [source: source, chunk_id: 0]", known, 4)))
check("reference list fails", any("numbered list" in p for p in studio.validate_doc(good + "\n## References\n1. x", known, 4)))
check("too few sources fails", any("distinct source" in p for p in studio.validate_doc("## A\n## B\n## C\n## D\n[%s]" % R[0], known, 4)))
check("citation to nothing fails", any("point at nothing" in p for p in studio.defects("a [resource-" + "f" * 32 + ", chunk_id: 1]", known)))
cit = ["/projects/p/datasets/9cec97de02474f3f804c%s?chunk=0" % R[1][-12:]]
check("mangled path rescued by suffix", studio.rescue_sources("x [source: source, chunk_id: 0]", cit, known) == "x [%s, chunk_id: 0]" % R[1])
check("ambiguous chunk left alone", "[source:" in studio.rescue_sources("x [source: s, chunk_id: 0]", cit + ["/p/resources/%s?chunk=0" % R[2]], known))
two = "# T\n## A\nx [source: s, chunk_id: 0]\n## B\ny [source: s, chunk_id: 0]\n"
out = studio.apply_rescue(two, [["/p/resources/%s?chunk=0" % R[0]], ["/p/resources/%s?chunk=0" % R[1]]], known)
check("per-section rescue keeps sections apart", R[0] in out.split("## B")[0] and R[1] in out.split("## B")[1])
print("\nFAILED" if bad else "\nALL PASS", bad)
sys.exit(1 if bad else 0)
