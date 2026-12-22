#!/usr/bin/env python3
from __future__ import annotations

import json
import urllib.request

from app.db import get_connection
from app.disciplines import classify_disciplines


def main() -> int:
    samples = [
        "Orel Wake Park",
        "Arena Wake",
        "Bear Wake Park",
        "WakeJump",
        "Waveriders",
        "Воднолыжный клуб «Вега»",
    ]
    out = []
    with get_connection() as conn, conn.cursor() as cur:
        for name in samples:
            cur.execute(
                """
                SELECT id::text, display_name
                FROM spots
                WHERE publication_status='published'
                  AND display_name ILIKE %(q)s
                ORDER BY display_name
                LIMIT 1
                """,
                {"q": f"%{name}%"},
            )
            row = cur.fetchone()
            if not row:
                out.append({"query": name, "found": False})
                continue
            sid, dname = row
            cur.execute(
                """
                SELECT raw_disciplines, candidate_kind
                FROM staging_candidates
                WHERE publication_status='merged'
                  AND (raw_name = %(n)s OR %(n)s ILIKE '%%' || raw_name || '%%')
                ORDER BY updated_at DESC NULLS LAST
                LIMIT 1
                """,
                {"n": dname},
            )
            st = cur.fetchone()
            raw_d = st[0] if st else None
            kind = st[1] if st else None
            classify = classify_disciplines(
                name=dname, raw_disciplines=raw_d, candidate_kind=kind
            )
            url = f"http://127.0.0.1:18081/v1/places/{sid}?entity_type=spot"
            # try common place detail paths
            card_disc = None
            for path in (
                f"/v1/public/places/{sid}",
                f"/v1/places/public/{sid}",
                f"/v1/map/places/{sid}",
            ):
                try:
                    with urllib.request.urlopen(
                        f"http://127.0.0.1:18081{path}", timeout=10
                    ) as resp:
                        payload = json.loads(resp.read().decode())
                    card_disc = payload.get("disciplines")
                    if card_disc is not None:
                        break
                except Exception:
                    continue
            # fallback via fetch_public_place
            if card_disc is None:
                from app.public_places import fetch_public_place

                card = fetch_public_place(conn, place_id=sid, include_live_services=False)
                card_disc = card.get("disciplines")
            out.append(
                {
                    "name": dname,
                    "id": sid,
                    "raw_disciplines": raw_d,
                    "candidate_kind": kind,
                    "classify": classify,
                    "card": card_disc,
                }
            )
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
