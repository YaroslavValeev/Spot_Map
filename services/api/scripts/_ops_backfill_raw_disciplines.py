#!/usr/bin/env python3
"""Backfill staging raw_disciplines for known venues (runtime card classify reads staging)."""

from __future__ import annotations

from app.db import get_connection

# match substring (ilike) → raw_disciplines + optional candidate_kind
RULES = [
    ("Waveriders", "WAKESURF;WAKEBOARD_BOAT;катер", "spot_or_club"),
    ("WakeJump", "WAKESURF;WAKEBOARD_BOAT;катер", "spot_or_club"),
    ("XWAVE", "WAKESURF;WAKEBOARD_BOAT;катер", "spot_or_club"),
    ("Take Wake", "WAKESURF;WAKEBOARD;катер;реверс", "spot_or_club"),
    ("Humanoid", "CABLE_REVERSE;WAKEBOARD_CABLE", "cable_installation"),
    ("Arena Wake", "CABLE_REVERSE;WAKEBOARD_CABLE", "cable_installation"),
    ("Kupchino", "CABLE_REVERSE;WAKEBOARD_CABLE", "cable_installation"),
    ("Endless Summer", "WAKESURF;WAKEBOARD_BOAT;катер", "spot_or_club"),
    ("WakeHome", "CABLE_REVERSE;WAKEBOARD_CABLE", "cable_installation"),
    ("WakeDivision", "CABLE_REVERSE;WAKEBOARD_CABLE", "cable_installation"),
    ("Istrawake", "CABLE_REVERSE;WAKEBOARD_CABLE", "cable_installation"),
    ("ISTRAWAKE", "CABLE_REVERSE;WAKEBOARD_CABLE", "cable_installation"),
]


def main() -> int:
    updated = 0
    with get_connection() as conn:
        for match, raw, kind in RULES:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE staging_candidates
                    SET raw_disciplines = %(raw)s,
                        candidate_kind = COALESCE(%(kind)s, candidate_kind),
                        updated_at = now()
                    WHERE publication_status IN ('merged', 'draft')
                      AND raw_name ILIKE %(q)s
                      AND (
                        raw_disciplines IS NULL
                        OR btrim(raw_disciplines) = ''
                        OR raw_disciplines = 'unknown'
                      )
                    """,
                    {"raw": raw, "kind": kind, "q": f"%{match}%"},
                )
                n = cur.rowcount
                updated += n
            conn.commit()
            print(f"{match}: rows={n}")
    print("total_updated", updated)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
