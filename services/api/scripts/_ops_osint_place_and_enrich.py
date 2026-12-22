#!/usr/bin/env python3
"""Place remaining staging via OSINT pack + Yandex geocode; publish; enrich cards."""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

from app.db import get_connection
from app.geocode import build_geocode_query, geocode_nominatim, normalize_query
from app.moderation import promote_candidate_with_geo, save_approx_points

OSINT = Path("/var/www/spotmap/data/imports/osint_geocode_contacts_2026-11-22.json")
RUSSIA = Path("/var/www/spotmap/data/imports/russia_compact.json")


def norm_name(value: str | None) -> str:
    text = (value or "").lower().strip()
    text = re.sub(r"[«»\"'()]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def find_osint(name: str, pack: list[dict[str, Any]]) -> dict[str, Any] | None:
    n = norm_name(name)
    for item in pack:
        exclude = norm_name(item.get("exclude"))
        if exclude and exclude in n:
            continue
        for m in item.get("match_names") or []:
            mm = norm_name(m)
            if mm and (mm in n or n in mm):
                return item
    return None


def published_names(conn) -> set[str]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT lower(display_name) FROM spots WHERE publication_status='published'"
        )
        return {norm_name(r[0]) for r in cur.fetchall()}


def upsert_profile(conn, spot_id: str, *, website=None, phone=None, telegram_url=None, booking_url=None, notes=None):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO spot_public_profiles (spot_id, website, phone, telegram_url, booking_url, notes_public, updated_at)
            VALUES (%(sid)s::uuid, %(website)s, %(phone)s, %(tg)s, %(booking)s, %(notes)s, now())
            ON CONFLICT (spot_id) DO UPDATE SET
              website = COALESCE(EXCLUDED.website, spot_public_profiles.website),
              phone = COALESCE(EXCLUDED.phone, spot_public_profiles.phone),
              telegram_url = COALESCE(EXCLUDED.telegram_url, spot_public_profiles.telegram_url),
              booking_url = COALESCE(EXCLUDED.booking_url, spot_public_profiles.booking_url),
              notes_public = COALESCE(EXCLUDED.notes_public, spot_public_profiles.notes_public),
              updated_at = now()
            """,
            {
                "sid": spot_id,
                "website": website,
                "phone": phone,
                "tg": telegram_url,
                "booking": booking_url,
                "notes": notes,
            },
        )
    conn.commit()


def enrich_russia_addresses(conn, russia: list[dict[str, Any]]) -> int:
    """Fill empty raw_address from russia research city/address."""
    by_name = {norm_name(x["name"]): x for x in russia if x.get("name")}
    updated = 0
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id::text, raw_name, raw_address, raw_region
            FROM staging_candidates
            WHERE publication_status='draft' AND approx_point IS NULL
            """
        )
        rows = cur.fetchall()
    for cand_id, name, address, region in rows:
        hit = by_name.get(norm_name(name))
        if not hit:
            continue
        new_addr = (hit.get("address") or "").strip() or (hit.get("city") or "").strip()
        new_region = (hit.get("region") or "").strip() or region
        website = (hit.get("source_url") or "").strip()
        if not new_addr and not website:
            continue
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE staging_candidates
                SET raw_address = COALESCE(NULLIF(%(addr)s,''), raw_address),
                    raw_region = COALESCE(NULLIF(%(region)s,''), raw_region),
                    source_url = COALESCE(NULLIF(%(url)s,''), source_url),
                    official_or_public_website = COALESCE(NULLIF(%(url)s,''), official_or_public_website),
                    updated_at = now()
                WHERE id = %(id)s::uuid
                """,
                {"id": cand_id, "addr": new_addr, "region": new_region, "url": website},
            )
        conn.commit()
        updated += 1
    return updated


def apply_osint_pack(conn, pack: list[dict[str, Any]]) -> dict[str, Any]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id::text, raw_name, raw_address, source_url, official_or_public_website
            FROM staging_candidates
            WHERE publication_status='draft'
            """
        )
        rows = cur.fetchall()
    points = []
    matched = 0
    for cand_id, name, address, source_url, website in rows:
        item = find_osint(name, pack)
        if not item or item.get("lat") is None or item.get("lng") is None:
            continue
        matched += 1
        evidence = item.get("evidence") or ""
        # soft hints ("geocode refine") — только адрес/сайт, точку ставит Яндекс
        if "geocode refine" not in evidence.lower():
            points.append(
                {
                    "candidate_id": cand_id,
                    "latitude": float(item["lat"]),
                    "longitude": float(item["lng"]),
                    "query": evidence or name,
                    "precision": "address",
                    "provider": "osint_web_2026-11-22",
                }
            )
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE staging_candidates
                SET raw_address = COALESCE(NULLIF(%(addr)s,''), raw_address),
                    source_url = COALESCE(NULLIF(%(url)s,''), source_url),
                    official_or_public_website = COALESCE(NULLIF(%(url)s,''), official_or_public_website),
                    updated_at = now()
                WHERE id=%(id)s::uuid
                """,
                {
                    "id": cand_id,
                    "addr": item.get("address") or "",
                    "url": item.get("website") or "",
                },
            )
        conn.commit()
    approx = save_approx_points(conn, points) if points else {"saved": 0, "skipped": 0}
    return {"matched": matched, "approx_points": len(points), "approx": approx}


def geocode_missing_nominatim(conn, *, sleep_s: float = 1.1) -> dict[str, Any]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id::text, raw_name, raw_region, raw_address
            FROM staging_candidates
            WHERE publication_status='draft' AND approx_point IS NULL
            ORDER BY raw_name
            """
        )
        rows = cur.fetchall()
    ok = fail = skip = 0
    points = []
    for cand_id, name, region, address in rows:
        try:
            query, _hint = build_geocode_query(name, region, address)
            query = normalize_query(query)
        except ValueError:
            skip += 1
            continue
        try:
            hit = geocode_nominatim(query)
        except Exception as exc:  # noqa: BLE001
            fail += 1
            print(f"GEO FAIL {name}: {type(exc).__name__}: {exc}")
            time.sleep(sleep_s)
            continue
        if hit is None:
            fail += 1
            print(f"GEO MISS {name}: {query}")
            time.sleep(sleep_s)
            continue
        points.append(
            {
                "candidate_id": cand_id,
                "latitude": hit.lat,
                "longitude": hit.lng,
                "query": hit.query,
                "precision": "address",
                "provider": "nominatim_ru_osint_pass",
            }
        )
        ok += 1
        print(f"GEO OK {name}: {hit.lat:.5f},{hit.lng:.5f}")
        time.sleep(sleep_s)
    approx = save_approx_points(conn, points) if points else {"saved": 0, "skipped": 0}
    return {"ok": ok, "fail": fail, "skip": skip, "approx": approx}


def apply_soft_osint_fallback(conn, pack: list[dict[str, Any]]) -> dict[str, Any]:
    """For still-missing: use soft OSINT coords (city/landmark level) after Nominatim miss."""
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id::text, raw_name
            FROM staging_candidates
            WHERE publication_status='draft' AND approx_point IS NULL
            """
        )
        rows = cur.fetchall()
    points = []
    for cand_id, name in rows:
        item = find_osint(name, pack)
        if not item or item.get("lat") is None:
            continue
        points.append(
            {
                "candidate_id": cand_id,
                "latitude": float(item["lat"]),
                "longitude": float(item["lng"]),
                "query": (item.get("evidence") or name) + " | soft_fallback",
                "precision": "name_region",
                "provider": "osint_soft_fallback_2026-11-22",
            }
        )
    approx = save_approx_points(conn, points) if points else {"saved": 0, "skipped": 0}
    return {"fallback_points": len(points), "approx": approx}


def publish_new(conn, pack: list[dict[str, Any]]) -> dict[str, Any]:
    existing = published_names(conn)
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id::text,
                   ST_Y(approx_point::geometry),
                   ST_X(approx_point::geometry),
                   COALESCE(legacy_row_id,''),
                   raw_name,
                   source_url,
                   official_or_public_website,
                   public_telegram_url
            FROM staging_candidates
            WHERE approx_point IS NOT NULL
              AND publication_status NOT IN ('published','merged')
            ORDER BY raw_name
            """
        )
        rows = cur.fetchall()
    ok = skip = fail = 0
    created_spot_ids: list[tuple[str, str, dict[str, Any] | None]] = []
    for cand_id, lat, lng, legacy, name, source_url, website, tg in rows:
        nn = norm_name(name)
        # skip near-duplicates already on map
        if any(nn and (nn in p or p in nn) for p in existing if p):
            skip += 1
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE staging_candidates
                    SET publication_status='merged', geo_status='verified', updated_at=now()
                    WHERE id=%(id)s::uuid
                    """,
                    {"id": cand_id},
                )
            conn.commit()
            print(f"SKIP DUP {legacy or '-'} {name}")
            continue
        osint = find_osint(name, pack)
        note = f"owner OSINT publish 2026-11-22 {(osint or {}).get('evidence') or legacy or name}"[:500]
        try:
            res = promote_candidate_with_geo(
                conn,
                candidate_id=cand_id,
                latitude=float(lat),
                longitude=float(lng),
                evidence_note=note,
                publish=True,
            )
            ok += 1
            existing.add(nn)
            created_spot_ids.append((res["spot_id"], name, osint))
            # profile from osint + staging urls
            upsert_profile(
                conn,
                res["spot_id"],
                website=(osint or {}).get("website") or website or source_url,
                phone=(osint or {}).get("phone"),
                telegram_url=(osint or {}).get("telegram_url") or tg,
                booking_url=(osint or {}).get("website") or website or source_url,
                notes=((osint or {}).get("evidence") or "")[:500] or None,
            )
            print(f"PUB {legacy or '-'} {name} -> {res['spot_id']}")
        except Exception as exc:  # noqa: BLE001
            fail += 1
            print(f"FAIL {legacy or '-'} {name}: {type(exc).__name__}: {exc}")
    return {"published": ok, "skipped_dup": skip, "failed": fail, "created": len(created_spot_ids)}


def enrich_existing_published(conn, pack: list[dict[str, Any]]) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT s.id::text, s.display_name, p.website, p.phone
            FROM spots s
            LEFT JOIN spot_public_profiles p ON p.spot_id = s.id
            WHERE s.publication_status='published'
            """
        )
        rows = cur.fetchall()
    n = 0
    for spot_id, name, website, phone in rows:
        item = find_osint(name, pack)
        if not item:
            continue
        if website and phone:
            continue
        upsert_profile(
            conn,
            spot_id,
            website=item.get("website") or website,
            phone=item.get("phone") or phone,
            telegram_url=item.get("telegram_url"),
            booking_url=item.get("website"),
            notes=(item.get("evidence") or "")[:500],
        )
        n += 1
        print(f"ENRICH {name}")
    return n


def counts(conn) -> dict[str, Any]:
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM spots WHERE publication_status='published'")
        spots = cur.fetchone()[0]
        cur.execute(
            """
            SELECT count(*) FROM staging_candidates
            WHERE publication_status='draft' AND approx_point IS NULL
            """
        )
        missing = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM spot_public_profiles")
        profiles = cur.fetchone()[0]
        cur.execute(
            """
            SELECT count(*) FROM spots s
            JOIN spot_public_profiles p ON p.spot_id=s.id
            WHERE s.publication_status='published'
              AND (p.website IS NOT NULL OR p.phone IS NOT NULL)
            """
        )
        with_contacts = cur.fetchone()[0]
    return {
        "published_spots": spots,
        "staging_missing_gps": missing,
        "profiles": profiles,
        "published_with_contacts": with_contacts,
    }


def main() -> int:
    pack = json.loads(OSINT.read_text(encoding="utf-8"))["items"]
    russia = json.loads(RUSSIA.read_text(encoding="utf-8")) if RUSSIA.is_file() else []

    with get_connection() as conn:
        print("BEFORE", counts(conn))
        print("russia address enrich", enrich_russia_addresses(conn, russia))
        print("osint pack", apply_osint_pack(conn, pack))
        print("nominatim geocode", geocode_missing_nominatim(conn))
        print("soft osint fallback", apply_soft_osint_fallback(conn, pack))
        print("publish", publish_new(conn, pack))
        print("enrich existing", enrich_existing_published(conn, pack))
        print("AFTER", counts(conn))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
