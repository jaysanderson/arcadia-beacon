"""Demo-scale cost guard (hard rule 15).

Every user gesture that triggers a metered platform call is counted here, in a sliding
window, so a shared demo URL cannot run up spend: no unbounded loops, no auto-refresh on
metered endpoints. Limits are deliberately generous for a live demo and tight for abuse.
"""
from __future__ import annotations

import time
from collections import defaultdict, deque

# class -> (max calls, window seconds, what the gesture does)
LIMITS: dict[str, tuple[int, int, str]] = {
    "answer": (40, 3600, "Cited answer (grounded generation, one model call)"),
    "agent": (8, 3600, "Agent test run (one agent run, one SQL tool call, one model call or two)"),
    "studio": (3, 86400, "QBR draft (outline + sections + review + build)"),
}

_hits: dict[str, deque[float]] = defaultdict(deque)


class BudgetExceeded(Exception):
    def __init__(self, cls: str, retry_in: int):
        mx, win, what = LIMITS[cls]
        mins = max(1, retry_in // 60)
        super().__init__(
            f"Demo budget guard: this gesture is limited to {mx} per {'hour' if win == 3600 else 'day'} "
            f"on the shared demo ({what}). Try again in about {mins} minute{'s' if mins != 1 else ''}."
        )
        self.cls = cls
        self.retry_in = retry_in


def take(cls: str) -> None:
    mx, win, _ = LIMITS[cls]
    now = time.time()
    q = _hits[cls]
    while q and now - q[0] > win:
        q.popleft()
    if len(q) >= mx:
        raise BudgetExceeded(cls, int(win - (now - q[0])))
    q.append(now)


def snapshot() -> list[dict]:
    now = time.time()
    out = []
    for cls, (mx, win, what) in LIMITS.items():
        q = _hits[cls]
        used = sum(1 for t in q if now - t <= win)
        out.append({"class": cls, "limit": mx, "window": "hour" if win == 3600 else "day", "used": used, "what": what})
    return out
