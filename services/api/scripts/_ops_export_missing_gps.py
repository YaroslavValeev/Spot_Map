#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

from app.db import get_connection

OUT = Path("/tmp/spotmap_missing_gps.json")


def main() -> int:
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            """
            SELECT id::text, legacy_row_id, raw_name, raw_region, raw_address,
                   source_url, official_or_public_website, public_telegram_url,
                   candidate_kind, source_snapshot
            FROM staging_candidates
            WHERE approx_point IS NULL
              AND publication_status = 'draft'
            ORDER BY legacy_row_id NULLS LAST, raw_name
            """
        )
        cols = [d.name for d in cur.description]
        items = [dict(zip(cols, row)) for row in cur.fetchall()]
    OUT.write_text(json.dumps({"count": len(items), "items": items}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUT} count={len(items)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
