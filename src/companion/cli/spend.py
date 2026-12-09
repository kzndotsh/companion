"""`companion spend`: what the paid calls cost, today, over the last week and in all, by purpose."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

from companion.core.clock import local_midnight, utc_now
from companion.core.types import RelationshipId
from companion.kit.command import Group, plain
from companion.settings import Settings
from companion.store.sqlite.store import Store


def run(db: Path, relationship: str, now: datetime | None = None) -> str:
    now = now or utc_now()
    midnight = local_midnight(now)
    with Store(db) as store:
        today = store.spend_since(RelationshipId(relationship), midnight)
        week = store.spend_since(RelationshipId(relationship), midnight - timedelta(days=6))
        ever = store.spend_since(RelationshipId(relationship), _EPOCH)
    cap = f"daily cap: {Settings.from_env().cap_text} (set COMPANION_DAILY_CAP_USD, or off)"
    if not ever:
        return f"no spend recorded yet\n{cap}\n"
    blocks = [_block("today", today), _block("last 7 days", week), _block("all time", ever)]
    return "\n".join([cap, *(line for b in blocks for line in ["", *b])]) + "\n"


# A bot idle for a week still has a history worth totalling.
_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


def _block(title: str, rows: list[tuple[str, str, int, float]]) -> list[str]:
    if not rows:
        return [f"{title}: nothing"]
    total = sum(r[3] for r in rows)
    lines = [f"{title}: ${total:.4f} over {sum(r[2] for r in rows)} calls"]
    return lines + [f"  {p:<14} {m:<34} {n:>5} calls  ${d:.4f}" for p, m, n, d in rows]


COMMANDS = (plain("spend", Group.RUNNING, "what the paid calls cost, by purpose", run),)
