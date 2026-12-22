import unittest

from app.map_queries import (
    merge_map_and_staging_rows,
    names_likely_same_venue,
    suppress_staging_near_verified,
)


class MapDedupeTests(unittest.TestCase):
    def test_suppress_same_brand_within_80m(self):
        verified = [{"lat": 55.957758, "lng": 37.508305, "name": "DolWake"}]
        staging = [
            {"lat": 55.95780, "lng": 37.50835, "name": "DolWake draft"},
            {"lat": 55.90, "lng": 37.40, "name": "Far club"},
        ]
        kept = suppress_staging_near_verified(verified, staging)
        self.assertEqual([r["name"] for r in kept], ["Far club"])

    def test_keep_different_brand_nearby(self):
        verified = [{"lat": 55.821375, "lng": 37.383401, "name": "Lawave"}]
        staging = [
            {"lat": 55.821401, "lng": 37.383705, "name": "Navolne Project"},
            {"lat": 55.821401, "lng": 37.383705, "name": "Point Break"},
        ]
        kept = suppress_staging_near_verified(verified, staging)
        self.assertEqual(
            sorted(r["name"] for r in kept),
            ["Navolne Project", "Point Break"],
        )

    def test_merge_keeps_verified_and_distinct_nearby_staging(self):
        verified = [{"lat": 55.0, "lng": 37.0, "name": "A", "pin_kind": "verified"}]
        staging = [
            {"lat": 55.0001, "lng": 37.0001, "name": "Near Brand", "pin_kind": "staging_approximate"},
            {"lat": 56.0, "lng": 38.0, "name": "Far", "pin_kind": "staging_approximate"},
        ]
        rows = merge_map_and_staging_rows(verified, staging)
        self.assertEqual([r["name"] for r in rows], ["A", "Near Brand", "Far"])

    def test_names_likely_same_venue(self):
        self.assertTrue(names_likely_same_venue("Go Wake", "Go Wake Park"))
        self.assertTrue(names_likely_same_venue("DolWake", "DolWake draft"))
        self.assertFalse(names_likely_same_venue("Lawave", "Navolne Project"))
        self.assertFalse(names_likely_same_venue("WakeStart", "Wake People River Spot"))


if __name__ == "__main__":
    unittest.main()
