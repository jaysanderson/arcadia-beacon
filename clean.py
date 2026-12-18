"""One shared sanitiser for every model-written string that reaches the browser.

The platform and the models invent citation shapes faster than rules can enumerate them, so this
module works the other way round: ANY substring that looks like a platform path is removed at the
server boundary. A span that carries a real resource id may be turned into a canonical token for the
studio, which draws badges from it; everything else is dropped. Nothing path-shaped leaves the server.
"""
from __future__ import annotations

import re
from typing import Callable

HEX = r"[0-9a-f]{32}"
_RID = re.compile(rf"resource-({HEX})")
_CHUNK = re.compile(r"[?&]chunk=(\d+)")

# A path span, with an optional wrapping parenthesis and an optional run of digits glued to it.
_PATH = r"""(?:/?projects/[^\s)\]]+|/?(?:datasets|resources)/(?:[0-9a-fA-F-]{8,}|\w*_id\b|resource-[0-9a-f]{32})[^\s)\]]*)"""
_LINK = re.compile(r"\[([^\[\]]{1,160})\]\(\s*(" + _PATH + r")\s*\)")
_BARE = re.compile(r"[ \t]*(?:\d+(?=\())?\(?\s*(" + _PATH + r")\)?")

_TAIL = [
    re.compile(r"\[[^\[\]]{0,160}$"),
    re.compile(r"(?:\[[^\[\]]{0,160}\])?\(\s*/?(?:projects(?:/[^\s)]*)?|p(?:r(?:o(?:j(?:e(?:c(?:t)?)?)?)?)?)?)?$"),
    re.compile(r"/?projects/[^\s)\]]*$"),
    re.compile(r"/?(?:datasets|resources)/[^\s)\]]*$"),
]


def _token(path: str, label: str | None, tokens: bool) -> str:
    if not tokens:
        return ""
    m = _RID.search(path)
    ch = _CHUNK.search(path)
    if m:
        rid = f"resource-{m.group(1)}"
        return f"[{rid}, chunk_id: {ch.group(1)}]" if ch else f"[{rid}]"
    if label:
        lab = label.strip()
        return f"[source: {lab}, chunk_id: {ch.group(1)}]" if ch else f"[source: {lab}]"
    return ""


def scrub_mapped(text: str, *, tokens: bool = False, partial: bool = False) -> tuple[str, Callable[[int], int]]:
    """Return (clean text, offset mapper from the original string to the clean one)."""
    src = text or ""
    edits: list[tuple[int, int, int]] = []  # (orig_start, orig_end, new_end)
    out: list[str] = []
    pos = 0
    n_out = 0
    spans: list[tuple[int, int, str]] = []
    for m in _LINK.finditer(src):
        spans.append((m.start(), m.end(), _token(m.group(2), m.group(1), tokens)))
    taken = [(a, b) for a, b, _ in spans]
    for m in _BARE.finditer(src):
        if any(a < m.end() and m.start() < b for a, b in taken):
            continue
        spans.append((m.start(), m.end(), _token(m.group(1), None, tokens)))
    spans.sort()
    for a, b, rep in spans:
        if a < pos:
            continue
        out.append(src[pos:a])
        n_out += a - pos
        out.append(rep)
        n_out += len(rep)
        edits.append((a, b, n_out))
        pos = b
    out.append(src[pos:])
    res = "".join(out)
    if partial:
        for rx in _TAIL:
            m = rx.search(res)
            if m and (len(res) - m.start()) < 260:
                res = res[: m.start()].rstrip("0123456789") if rx is _TAIL[1] else res[: m.start()]
                break
        res = res.rstrip() if partial and res.endswith(" ") else res

    def mapper(p: int) -> int:
        new = p
        last = None
        for a, b, ne in edits:
            if b <= p:
                last = (b, ne)
            elif a < p:
                return ne
            else:
                break
        if last:
            new = last[1] + (p - last[0])
        return min(new, len(res))

    return res, mapper


def scrub(text: str, *, tokens: bool = False, partial: bool = False) -> str:
    return scrub_mapped(text, tokens=tokens, partial=partial)[0]


def has_path(text: str) -> bool:
    return bool(re.search(r"projects/|\]\(/|(?:datasets|resources)/(?:[0-9a-fA-F-]{8,}|\w*_id)", text or ""))


def scrub_any(obj, *, tokens: bool = False):
    """Scrub every string inside a JSON-like structure."""
    if isinstance(obj, str):
        return scrub(obj, tokens=tokens)
    if isinstance(obj, list):
        return [scrub_any(x, tokens=tokens) for x in obj]
    if isinstance(obj, dict):
        return {k: scrub_any(v, tokens=tokens) for k, v in obj.items()}
    return obj


# ---------- studio: collapse every citation style to one canonical form ----------

_REF_BLOCK = re.compile(r"^::: \{#reference-(\d+)\}\s*\n(.*?)\n:::\s*$", re.M | re.S)
_REF_LINE = re.compile(r"^\s*\d+\.\s*\**\s*(.+?)\s*\**\.?\s*$", re.S)
_REF_TOKEN = re.compile(r"\[\[(\d+)\]\(#reference-\d+\)\]")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def match_filename(name: str, files: dict[str, str]) -> str | None:
    """files: normalised stem -> resource id. Exact, then containment, then the longest shared prefix."""
    n = _norm(re.sub(r"\.txt$", "", name.strip(" *.")))
    if len(n) < 8:
        return None
    if n in files:
        return files[n]
    for k, rid in files.items():
        if k.startswith(n) or n.startswith(k):
            return rid
    best, score = None, 0
    for k, rid in files.items():
        i = 0
        while i < min(len(k), len(n)) and k[i] == n[i]:
            i += 1
        if i > score:
            best, score = rid, i
    return best if score >= 24 else None


_META = re.compile(r"\n*-{3}\s*JSON_METADATA\b.*?(?:\n-{3}\s*(?=\n|$)|\Z)", re.S)
_NOCOLON = re.compile(r"(resource-[0-9a-f]{8,32})\s+chunk_id\s+(\d+)")


def pre(text: str) -> str:
    """Remove the platform's trailing JSON_METADATA block and normalise 'resource-x chunk_id N' to the colon form."""
    return _NOCOLON.sub(r"\1, chunk_id: \2", _META.sub("", text or ""))


def canon_doc(markdown: str, files: dict[str, str]) -> str:
    """Rewrite reference-style citations to [resource-id] tokens.

    A reference that resolves to a contract becomes a badge token. One that does not stays as a plain
    numbered entry under References, and its marker is plain text, never a dead badge.
    """
    md = pre(markdown)
    refs: dict[str, tuple[str | None, str]] = {}
    for m in _REF_BLOCK.finditer(md):
        line = _REF_LINE.match(m.group(2).strip())
        name = (line.group(1) if line else m.group(2)).strip(" *")
        refs[m.group(1)] = (match_filename(name, files), name)
    if not refs and not _REF_TOKEN.search(md):
        return md

    def tok(m: "re.Match[str]") -> str:
        rid = refs.get(m.group(1), (None, ""))[0]
        return f"[{rid}]" if rid else f"({m.group(1)})"

    body = _REF_TOKEN.sub(tok, md)
    body = _REF_BLOCK.sub("", body)
    body = re.sub(r"\n## References\s*$", "", body.rstrip()) if refs else body
    body = re.sub(r"\n{3,}", "\n\n", body).rstrip() + "\n"
    loose = [(n, name) for n, (rid, name) in sorted(refs.items(), key=lambda kv: int(kv[0])) if not rid]
    if loose:
        body += "\n## References\n\n" + "\n".join(f"{n}. {name}" for n, name in loose) + "\n"
    return body
