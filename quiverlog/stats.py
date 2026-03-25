from dataclasses import dataclass
from typing import Optional

from quiverlog.models import ArrowScore, Pass, ShootingSession


@dataclass
class ScoreSummary:
    count: int
    total_rings: int
    average: Optional[float]
    min_ring: Optional[int]
    max_ring: Optional[int]
    histogram: dict  # keys "0".."9", "10", "10x" (inner 10)


def _empty_histogram() -> dict:
    h = {str(i): 0 for i in range(10)}
    h["10"] = 0
    h["10x"] = 0
    return h


def _summary_from_scores(rows: list) -> ScoreSummary:
    if not rows:
        return ScoreSummary(0, 0, None, None, None, _empty_histogram())
    rings = [r.rings for r in rows]
    hist = _empty_histogram()
    for r in rows:
        if r.rings == 10 and r.is_inner_ten:
            hist["10x"] += 1
        elif r.rings == 10:
            hist["10"] += 1
        else:
            hist[str(r.rings)] += 1
    return ScoreSummary(
        count=len(rings),
        total_rings=sum(rings),
        average=sum(rings) / len(rings),
        min_ring=min(rings),
        max_ring=max(rings),
        histogram=hist,
    )


def pass_summary(pass_obj: Pass) -> ScoreSummary:
    rows = pass_obj.scores.order_by(ArrowScore.shot_index).all()
    return _summary_from_scores(rows)


def session_totals(session: ShootingSession) -> ScoreSummary:
    rows = (
        ArrowScore.query.join(Pass)
        .filter(Pass.shooting_session_id == session.id)
        .all()
    )
    return _summary_from_scores(rows)


def goal_progress(session: ShootingSession, totals: ScoreSummary):
    """
    Returns dict with keys: goal_type, goal_value, current, progress_ratio (0-1 or None), met (bool).
    """
    gt = session.goal_type
    gv = session.goal_value
    if totals.count == 0:
        avg = None
    else:
        avg = totals.average

    if gt == "total_arrows":
        current = float(totals.count)
        ratio = current / gv if gv else None
        met = current >= gv
    elif gt == "session_total_rings":
        current = float(totals.total_rings)
        ratio = current / gv if gv else None
        met = current >= gv
    elif gt == "record_average":
        current = avg
        ratio = None
        met = False
    else:
        current = 0.0
        ratio = None
        met = False

    has_target = gt in ("total_arrows", "session_total_rings")

    return {
        "goal_type": gt,
        "goal_value": gv,
        "has_target": has_target,
        "current": current,
        "progress_ratio": min(ratio, 1.0) if ratio is not None else None,
        "met": met,
    }
