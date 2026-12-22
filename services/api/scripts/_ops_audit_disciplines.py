#!/usr/bin/env python3
"""Audit published spot card disciplines (false wakesurf-family defaults)."""
from __future__ import annotations

import json
from collections import Counter

from app.db import get_connection
from app.disciplines import classify_disciplines
from app.public_places import fetch_public_place

SUSPECT = {"wakesurf", "wakeskim", "wakesurf_longboard", "wakefoil"}


def main() -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT s.id::text, s.display_name,
                   sc.raw_disciplines, sc.candidate_kind
            FROM spots s
            LEFT JOIN LATERAL (
              SELECT raw_disciplines, candidate_kind
              FROM staging_candidates sc
              WHERE sc.publication_status = 'merged'
                AND (sc.raw_name = s.display_name OR s.display_name ILIKE '%' || sc.raw_name || '%')
              ORDER BY updated_at DESC NULLS LAST
              LIMIT 1
            ) sc ON TRUE
            WHERE s.publication_status = 'published'
            ORDER BY s.display_name
            """
        )
        rows = cur.fetchall()

    primary_counts: Counter[str] = Counter()
    suspect_cards = []
    emptyish = 0
    for sid, name, raw_d, kind in rows:
        slugs = classify_disciplines(
            name=name, raw_disciplines=raw_d, candidate_kind=kind
        )
        try:
            card = fetch_public_place(conn, place_id=sid, include_live_services=False)
            card_slugs = card.get("disciplines") or []
        except Exception as exc:  # noqa: BLE001
            card_slugs = [f"ERR:{exc}"]
        primary = (card.get("primary_discipline") if isinstance(card_slugs, list) else None)
        # re-fetch primary safely
        from app.disciplines import primary_discipline

        primary = primary_discipline(slugs)
        primary_counts[primary or "none"] += 1
        if not slugs:
            emptyish += 1
        wake_parkish = any(
            x in (name or "").lower()
            for x in ("wake park", "вейкпарк", "вейк-парк", "wakepark", "вейк парк")
        )
        if wake_parkish and (SUSPECT & set(slugs)) and "cable" not in " ".join(slugs):
            suspect_cards.append(
                {
                    "id": sid,
                    "name": name,
                    "raw_disciplines": raw_d,
                    "candidate_kind": kind,
                    "classify": slugs,
                    "card": card_slugs,
                }
            )
        elif not raw_d and not kind and (SUSPECT & set(slugs)):
            suspect_cards.append(
                {
                    "id": sid,
                    "name": name,
                    "raw_disciplines": raw_d,
                    "candidate_kind": kind,
                    "classify": slugs,
                    "card": card_slugs,
                    "reason": "empty_raw_default_family",
                }
            )

    print(
        json.dumps(
            {
                "published": len(rows),
                "primary_counts": dict(primary_counts),
                "suspect_count": len(suspect_cards),
                "suspect_sample": suspect_cards[:25],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
