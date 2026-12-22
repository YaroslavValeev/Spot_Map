#!/usr/bin/env python3
"""One-shot ops: import known registries with GPS, publish all staging approx pins.

Safe rules:
- never invent coordinates
- skip exclude_non_spot / nested_only without own GPS
- Russia research without exact_geo → staging draft only (no map pin)
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

from app.db import get_connection
from app.moderation import promote_candidate_with_geo, save_approx_points
from app.staging_import import normalize_candidate_kind, normalize_geo_status, normalize_operation_status

ROOT = Path("/var/www/spotmap")
IMPORTS = ROOT / "data" / "imports"
MASTER86 = IMPORTS / "SpotMap_Master_86_2026-11-14.csv"
RUSSIA_NDJSON = IMPORTS / "staging_only.ndjson"
PROMOTE_JSON = IMPORTS / "promote_targets_approx.json"


def _fp(legacy: str, name: str, kind: str) -> str:
    base = f"legacy:{kind}:{legacy}".strip().lower() if legacy else f"name:{kind}:{name}".lower()
    return hashlib.sha256(base.encode("utf-8")).hexdigest()


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parse_float(v):
    try:
        if v is None or str(v).strip() == "":
            return None
        return float(str(v).replace(",", ".").strip())
    except ValueError:
        return None


UPSERT_SQL = """
INSERT INTO staging_candidates (
  legacy_row_id, fingerprint, raw_name, raw_region, raw_address,
  raw_segment, raw_category, raw_disciplines, candidate_kind,
  official_or_public_website, public_telegram_url, source_url,
  source_snapshot, source_sha256, geo_status, operation_status, publication_status
) VALUES (
  %(legacy_row_id)s, %(fingerprint)s, %(raw_name)s, %(raw_region)s, %(raw_address)s,
  %(raw_segment)s, %(raw_category)s, %(raw_disciplines)s, %(candidate_kind)s,
  %(website)s, %(telegram)s, %(source_url)s,
  %(source_snapshot)s, %(source_sha256)s, %(geo_status)s, %(operation_status)s, 'draft'
)
ON CONFLICT (fingerprint) DO UPDATE SET
  raw_name = EXCLUDED.raw_name,
  raw_region = EXCLUDED.raw_region,
  raw_address = EXCLUDED.raw_address,
  raw_disciplines = COALESCE(EXCLUDED.raw_disciplines, staging_candidates.raw_disciplines),
  candidate_kind = EXCLUDED.candidate_kind,
  official_or_public_website = COALESCE(EXCLUDED.official_or_public_website, staging_candidates.official_or_public_website),
  public_telegram_url = COALESCE(EXCLUDED.public_telegram_url, staging_candidates.public_telegram_url),
  source_url = COALESCE(EXCLUDED.source_url, staging_candidates.source_url),
  source_snapshot = EXCLUDED.source_snapshot,
  source_sha256 = EXCLUDED.source_sha256,
  geo_status = CASE
    WHEN staging_candidates.geo_status = 'verified' THEN staging_candidates.geo_status
    ELSE EXCLUDED.geo_status
  END,
  updated_at = now()
WHERE staging_candidates.publication_status NOT IN ('published', 'merged')
RETURNING id::text, (xmax = 0) AS inserted
"""


def import_master86(conn) -> dict:
    if not MASTER86.is_file():
        return {"error": f"missing {MASTER86}"}
    rows = list(csv.DictReader(MASTER86.open(encoding="utf-8-sig", newline="")))
    upserted = 0
    with_gps = 0
    skipped = 0
    points = []
    for row in rows:
        status = (row.get("map_status") or "").strip()
        if status in {"exclude_non_spot", "nested_only"}:
            skipped += 1
            continue
        name = (row.get("name") or "").strip()
        if not name:
            skipped += 1
            continue
        legacy = (row.get("legacy_row_id") or row.get("record_id") or "").strip() or None
        entity = (row.get("entity_type") or "").strip().lower()
        if "cable" in entity or (row.get("installation_type") or "").strip():
            kind = "cable_installation"
        else:
            kind = "spot_or_club"
        kind = normalize_candidate_kind(kind)
        lat = _parse_float(row.get("latitude"))
        lng = _parse_float(row.get("longitude"))
        map_ok = lat is not None and lng is not None and 41.0 <= lat <= 82.0 and 19.0 <= lng <= 180.0
        snapshot = (
            f"map_status={status}; scope={row.get('coordinate_scope')}; "
            f"note={row.get('note')}; researched_at={row.get('researched_at')}"
        )[:2000]
        payload = {
            "legacy_row_id": legacy,
            "fingerprint": _fp(legacy or name, name, kind),
            "raw_name": name,
            "raw_region": (row.get("region") or "").strip() or None,
            "raw_address": (row.get("location_description") or "").strip() or None,
            "raw_segment": (row.get("raw_segment") or "master86_2026-11-14").strip() or None,
            "raw_category": (row.get("raw_category") or "registry86").strip() or None,
            "raw_disciplines": (row.get("discipline_source") or "").strip() or None,
            "candidate_kind": kind,
            "website": (row.get("official_or_public_website") or "").strip() or None,
            "telegram": (row.get("public_telegram_url") or "").strip() or None,
            "source_url": (row.get("source_url") or "").strip() or None,
            "source_snapshot": snapshot,
            "source_sha256": _sha(snapshot),
            "geo_status": "approximate" if map_ok else normalize_geo_status(row.get("geo_status")),
            "operation_status": normalize_operation_status(row.get("operation_status")),
        }
        with conn.cursor() as cur:
            cur.execute(UPSERT_SQL, payload)
            got = cur.fetchone()
        conn.commit()
        if not got:
            skipped += 1
            continue
        upserted += 1
        cand_id = got[0]
        if map_ok:
            with_gps += 1
            points.append(
                {
                    "candidate_id": cand_id,
                    "latitude": float(lat),
                    "longitude": float(lng),
                    "query": f"master86:{legacy or name}",
                    "precision": "address",
                    "provider": "master86_registry_2026-11-14",
                }
            )
    approx = save_approx_points(conn, points) if points else {"saved": 0, "skipped": 0}
    return {"rows": len(rows), "upserted": upserted, "with_gps": with_gps, "skipped": skipped, "approx": approx}


def import_russia_ndjson(conn) -> dict:
    if not RUSSIA_NDJSON.is_file():
        return {"error": f"missing {RUSSIA_NDJSON}"}
    upserted = 0
    skipped = 0
    for line in RUSSIA_NDJSON.open(encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        name = (obj.get("name") or "").strip()
        if not name:
            skipped += 1
            continue
        region = (obj.get("region") or "").strip() or None
        city = (obj.get("city") or "").strip() or None
        kind_guess = (obj.get("kind_guess") or "Club").strip().lower()
        kind = "cable_installation" if "install" in kind_guess else "spot_or_club"
        legacy = f"RU2026-{re.sub(r'[^a-zA-Z0-9]+', '-', name)[:40].strip('-').lower()}"
        snapshot = json.dumps(obj, ensure_ascii=False)[:2000]
        payload = {
            "legacy_row_id": legacy,
            "fingerprint": _fp(legacy, name, kind),
            "raw_name": name,
            "raw_region": region,
            "raw_address": city,
            "raw_segment": "russia_research_2026-11-22",
            "raw_category": f"grade_{(obj.get('grade') or 'B')}",
            "raw_disciplines": None,
            "candidate_kind": kind,
            "website": None,
            "telegram": None,
            "source_url": (obj.get("source_url") or "").strip() or None,
            "source_snapshot": snapshot,
            "source_sha256": _sha(snapshot),
            "geo_status": "missing",  # exact_geo always null in this pack
            "operation_status": "unknown",
        }
        with conn.cursor() as cur:
            cur.execute(UPSERT_SQL, payload)
            got = cur.fetchone()
        conn.commit()
        if got:
            upserted += 1
        else:
            skipped += 1
    return {"upserted": upserted, "skipped": skipped, "map_pins": 0, "note": "no exact_geo in Russia pack"}


def apply_promote_json(conn) -> dict:
    if not PROMOTE_JSON.is_file():
        return {"error": f"missing {PROMOTE_JSON}"}
    items = json.loads(PROMOTE_JSON.read_text(encoding="utf-8"))["items"]
    by_legacy = {it["legacy_row_id"]: it for it in items if it.get("lat") and it.get("lng")}
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id::text, legacy_row_id FROM staging_candidates WHERE legacy_row_id = ANY(%s)",
            (list(by_legacy.keys()),),
        )
        rows = cur.fetchall()
    points = []
    for cand_id, legacy in rows:
        it = by_legacy[legacy]
        points.append(
            {
                "candidate_id": cand_id,
                "latitude": float(it["lat"]),
                "longitude": float(it["lng"]),
                "query": it.get("approx_geocode_query") or it.get("raw_name") or legacy,
                "precision": "address",
                "provider": it.get("approx_geocode_provider") or "research_approx",
            }
        )
    result = save_approx_points(conn, points) if points else {"saved": 0, "skipped": 0}
    return {"matched": len(points), "approx": result}


def publish_all_with_approx(conn) -> dict:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id::text,
                   ST_Y(approx_point::geometry),
                   ST_X(approx_point::geometry),
                   COALESCE(legacy_row_id, ''),
                   raw_name
            FROM staging_candidates
            WHERE approx_point IS NOT NULL
              AND publication_status NOT IN ('published', 'merged')
            ORDER BY legacy_row_id NULLS LAST, raw_name
            """
        )
        rows = cur.fetchall()
    ok = fail = 0
    errors = []
    for cand_id, lat, lng, legacy, name in rows:
        note = f"owner batch publish 2026-11-22 approx {legacy or name}"[:500]
        try:
            promote_candidate_with_geo(
                conn,
                candidate_id=cand_id,
                latitude=float(lat),
                longitude=float(lng),
                evidence_note=note,
                publish=True,
            )
            ok += 1
            print(f"OK {legacy or '-'} {name}")
        except Exception as exc:  # noqa: BLE001
            fail += 1
            msg = f"FAIL {legacy or '-'} {name}: {type(exc).__name__}: {exc}"
            errors.append(msg)
            print(msg)
    return {"candidates": len(rows), "published_ok": ok, "failed": fail, "errors": errors[:20]}


def counts(conn) -> dict:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT publication_status, geo_status, count(*)::int, count(approx_point)::int
            FROM staging_candidates
            GROUP BY 1, 2
            ORDER BY 1, 2
            """
        )
        staging = cur.fetchall()
        cur.execute("SELECT publication_status, count(*)::int FROM spots GROUP BY 1 ORDER BY 1")
        spots = cur.fetchall()
    return {"staging": staging, "spots": spots}


def main() -> int:
    print("=== counts before ===")
    with get_connection() as conn:
        print(counts(conn))
        print("=== import master86 ===")
        print(import_master86(conn))
        print("=== apply promote_targets_approx.json ===")
        print(apply_promote_json(conn))
        print("=== import russia ndjson (no GPS) ===")
        print(import_russia_ndjson(conn))
        print("=== publish all staging with approx_point ===")
        print(publish_all_with_approx(conn))
        print("=== counts after ===")
        print(counts(conn))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
