"""Map region presets for embed/API filters.

moscow_city is an operational SpotMap region (not a cadastral GIS layer).
Owner decision 2026-11-22: Crocus / Myakinino count as Moscow.
"""

from __future__ import annotations

from typing import Any

# Operational viewport for moscow_city embed (minLng, minLat, maxLng, maxLat).
# Covers city + New Moscow corridor; not a cadastral boundary.
MOSCOW_CITY_VIEWPORT_BBOX: tuple[float, float, float, float] = (
    37.30,
    55.35,
    37.95,
    55.95,
)

# Coarse geometry gate for unnamed rows (city + New Moscow).
# Myakinino/Crocus west-of-MKAD are covered primarily via allowlist text.
MOSCOW_CITY_GEOMETRY_BBOX: tuple[float, float, float, float] = (
    37.35,
    55.40,
    37.90,
    55.92,
)

# Always treat as Moscow even if GPS is slightly west of MKAD / labeled МО.
MOSCOW_CITY_ALLOWLIST_TOKENS: tuple[str, ...] = (
    "мякинино",
    "myakinino",
    "крокус",
    "crocus",
    "shore house",
    "сберсити",
    "sber city",
    "рублёво-архангельск",
    "рублево-архангельск",
    "riverclubsurf",
    "river club surf",
)

REGION_CATALOG: dict[str, dict[str, Any]] = {
    "moscow_city": {
        "slug": "moscow_city",
        "label": "Москва (город)",
        "viewport_bbox": MOSCOW_CITY_VIEWPORT_BBOX,
        "geometry_bbox": MOSCOW_CITY_GEOMETRY_BBOX,
        "notes": (
            "Operational SpotMap region. Includes city/New Moscow by address+geometry; "
            "Crocus/Myakinino/Shore House/SberCity counted as Moscow by owner decision 2026-11-22."
        ),
    }
}


def known_region_slugs() -> set[str]:
    return set(REGION_CATALOG)


def get_region(slug: str | None) -> dict[str, Any] | None:
    if not slug:
        return None
    return REGION_CATALOG.get(slug.strip().lower())


def _blob(*parts: str | None) -> str:
    return " ".join((p or "").lower() for p in parts)


def _has_moscow_city_label(text: str) -> bool:
    if "новая москва" in text:
        return True
    if "москва" not in text:
        return False
    # Pure oblast labels without city marker.
    if ("московская область" in text or "московская обл" in text) and not any(
        t in text for t in ("москва,", "москва ", "г. москва", "город москва", "новая москва")
    ):
        return False
    if text.startswith("мо,") or text.startswith("мо ") or ", мо," in text or " мо/" in text:
        # "МО, ..." unless also explicitly Moscow city / allowlist.
        if "москва" not in text and "новая москва" not in text:
            return False
    return True


def _in_bbox(lat: float, lng: float, bbox: tuple[float, float, float, float]) -> bool:
    min_lng, min_lat, max_lng, max_lat = bbox
    return min_lng <= lng <= max_lng and min_lat <= lat <= max_lat


def row_matches_region(row: dict[str, Any], region_slug: str | None) -> bool:
    """Return True if row belongs to the named operational region."""
    if not region_slug:
        return True
    region = get_region(region_slug)
    if not region:
        return False

    name = row.get("name") or row.get("raw_name") or ""
    address = row.get("raw_address") or row.get("address") or ""
    text = _blob(name, address)

    if any(token in text for token in MOSCOW_CITY_ALLOWLIST_TOKENS):
        return True
    if _has_moscow_city_label(text):
        return True

    try:
        lat = float(row["lat"])
        lng = float(row["lng"])
    except (KeyError, TypeError, ValueError):
        return False
    return _in_bbox(lat, lng, tuple(region["geometry_bbox"]))


def filter_rows_by_region(
    rows: list[dict[str, Any]],
    region_slug: str | None,
) -> list[dict[str, Any]]:
    if not region_slug:
        return rows
    return [r for r in rows if row_matches_region(r, region_slug)]


def region_meta(region_slug: str | None) -> dict[str, Any] | None:
    region = get_region(region_slug)
    if not region:
        return None
    min_lng, min_lat, max_lng, max_lat = region["viewport_bbox"]
    return {
        "slug": region["slug"],
        "label": region["label"],
        "viewport_bbox": {
            "min_lng": min_lng,
            "min_lat": min_lat,
            "max_lng": max_lng,
            "max_lat": max_lat,
        },
        "restrict_pan": True,
        "notes": region.get("notes"),
    }
