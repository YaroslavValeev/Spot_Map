import unittest

from app.regions import (
    filter_rows_by_region,
    get_region,
    region_meta,
    row_matches_region,
)


class MoscowCityRegionTests(unittest.TestCase):
    def test_region_catalog(self):
        region = get_region("moscow_city")
        self.assertIsNotNone(region)
        self.assertEqual(region["slug"], "moscow_city")
        meta = region_meta("moscow_city")
        self.assertTrue(meta["restrict_pan"])
        self.assertIn("viewport_bbox", meta)

    def test_crocus_and_myakinino_are_moscow(self):
        crocus = {
            "name": "Акватория Wake Division — Крокус",
            "raw_address": "Крокус",
            "lat": 55.82,
            "lng": 37.39,
        }
        myakinino = {
            "name": "RiverClubSurf",
            "raw_address": "Мякинино / Крокус, МКАД 66 км к5",
            "lat": 55.822706,
            "lng": 37.382988,
        }
        self.assertTrue(row_matches_region(crocus, "moscow_city"))
        self.assertTrue(row_matches_region(myakinino, "moscow_city"))

    def test_explicit_moscow_address(self):
        row = {
            "name": "BestWave",
            "raw_address": "Москва, Карамышевская наб. 13",
            "lat": 55.772083,
            "lng": 37.461454,
        }
        self.assertTrue(row_matches_region(row, "moscow_city"))

    def test_far_city_excluded(self):
        nn = {
            "name": "WAKE52",
            "raw_address": "Нижний Новгород, Сормовский парк",
            "lat": 56.34309,
            "lng": 43.85918,
        }
        self.assertFalse(row_matches_region(nn, "moscow_city"))

    def test_oblast_only_label_excluded(self):
        row = {
            "name": "WannaWake",
            "raw_address": "МО, Наро-Фоминский округ",
            "lat": 55.35,
            "lng": 36.54,
        }
        self.assertFalse(row_matches_region(row, "moscow_city"))

    def test_filter_rows(self):
        rows = [
            {
                "name": "SecretSpot (WakeDivision)",
                "raw_address": "Тверская обл., Конаковский р-н",
                "lat": 56.748505,
                "lng": 36.959637,
            },
            {
                "name": "FENIX Wake & Surf School",
                "raw_address": "Москва, Карамышевская наб., 13",
                "lat": 55.772083,
                "lng": 37.461454,
            },
            {
                "name": "Акватория Wake Division — Крокус",
                "raw_address": "Крокус",
                "lat": 55.82,
                "lng": 37.39,
            },
        ]
        out = filter_rows_by_region(rows, "moscow_city")
        names = {r["name"] for r in out}
        self.assertIn("FENIX Wake & Surf School", names)
        self.assertIn("Акватория Wake Division — Крокус", names)
        self.assertNotIn("SecretSpot (WakeDivision)", names)


if __name__ == "__main__":
    unittest.main()
