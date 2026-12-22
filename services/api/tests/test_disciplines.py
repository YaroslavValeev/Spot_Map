import unittest

from app.disciplines import (
    DISCIPLINE_CATALOG,
    SPORT_SLUGS,
    WAKESURF_FAMILY,
    WATERSKI_CLUB_TAGS,
    classify_disciplines,
    count_disciplines,
    enrich_row_disciplines,
    expand_filter_selection,
    primary_discipline,
)


class DisciplineClassifyTests(unittest.TestCase):
    def test_catalog_excludes_removed(self):
        slugs = {i["slug"] for i in DISCIPLINE_CATALOG}
        for banned in ("kneeboard", "barefoot", "wakeskate_cable", "show_ski", "sup"):
            self.assertNotIn(banned, slugs)
        self.assertIn("wakesurf_longboard", slugs)
        self.assertIn("wakefoil", slugs)
        self.assertIn("wakeskate", slugs)
        self.assertEqual(SPORT_SLUGS, frozenset(i["slug"] for i in DISCIPLINE_CATALOG if i["kind"] == "sport"))

    def test_pool(self):
        tags = classify_disciplines(
            name="WAKESTYLE — бассейн «Энигма»",
            raw_disciplines="Крытый вейк на лебёдке, 50-метровый бассейн",
        )
        self.assertIn("cable_pool", tags)
        self.assertIn("wakeboard_cable", tags)
        self.assertIn("waterski_cable", tags)
        self.assertNotIn("wakeskate", tags)  # скейт только кольцо/реверс
        self.assertEqual(primary_discipline(tags), "cable_pool")

    def test_ring_gets_wakeskate_and_waterski_cable(self):
        tags = classify_disciplines(
            name="Полати Кровати",
            raw_disciplines="Кольцо / 2 реверса",
        )
        self.assertIn("cable_ring", tags)
        self.assertIn("cable_reverse", tags)
        self.assertIn("wakeskate", tags)
        self.assertIn("waterski_cable", tags)
        self.assertIn("wakeboard_cable", tags)

    def test_wakesurf_family_colocated(self):
        tags = classify_disciplines(
            name="BestWave",
            raw_disciplines="Вейксерф",
            raw_address="Москва, Карамышевская наб. 13",
        )
        self.assertIn("wakesurf", tags)
        self.assertIn("wakeskim", tags)
        # foil/longboard require explicit mention — not auto-invented on card
        self.assertNotIn("wakefoil", tags)
        self.assertNotIn("wakesurf_longboard", tags)
        self.assertNotIn("sup", tags)
        # filters still expand full family
        self.assertTrue(WAKESURF_FAMILY.issubset(expand_filter_selection({"wakesurf"})))

    def test_waterski_club_suite(self):
        tags = classify_disciplines(
            name="Воднолыжный клуб «Вега»",
            raw_disciplines="WATER_SKI",
        )
        self.assertTrue(WATERSKI_CLUB_TAGS.issubset(tags))

    def test_sup_not_emitted(self):
        tags = classify_disciplines(name="SUP Club", raw_disciplines="сапборд SUP paddle")
        self.assertNotIn("sup", tags)

    def test_removed_slugs_never_emitted(self):
        tags = classify_disciplines(
            name="Test",
            raw_disciplines="ниборд барефут wakeskate_cable kneeboard barefoot",
        )
        self.assertNotIn("kneeboard", tags)
        self.assertNotIn("barefoot", tags)
        self.assertNotIn("wakeskate_cable", tags)

    def test_legacy_filter_alias(self):
        expanded = expand_filter_selection({"wakesurf_skim"})
        self.assertTrue(WAKESURF_FAMILY.issubset(expanded))

    def test_enrich_and_counts(self):
        row = enrich_row_disciplines(
            {
                "name": "Полати Кровати",
                "raw_disciplines": "Кольцо / 2 реверса",
                "entity_type": "other",
            }
        )
        self.assertIn("cable_ring", row["disciplines"])
        self.assertIn("wakeskate", row["disciplines"])
        counts = count_disciplines([row])
        self.assertGreaterEqual(counts["cable_ring"], 1)
        self.assertGreaterEqual(counts["wakeskate"], 1)

    def test_cable_only_strips_noisy_boat_tags(self):
        tags = classify_disciplines(
            name="WakeHome",
            raw_disciplines="CABLE_REVERSE;реверсивная лебёдка;WAKESURF;WAKEBOARD_BOAT",
            candidate_kind="cable_installation",
        )
        self.assertIn("cable_reverse", tags)
        self.assertIn("wakeboard_cable", tags)
        self.assertIn("waterski_cable", tags)
        self.assertIn("wakeskate", tags)
        for boat in ("wakesurf", "wakeskim", "wakesurf_longboard", "wakefoil", "wakeboard_boat"):
            self.assertNotIn(boat, tags)

    def test_water_ski_on_cable_is_not_classic_club(self):
        tags = classify_disciplines(
            name="Вейк-парк Мякинино (Живописная бухта)",
            raw_disciplines="CABLE_CIRCUIT;кольцевая лебёдка;WAKEBOARD_CABLE;WATER_SKI",
            candidate_kind="cable_installation",
        )
        self.assertIn("cable_ring", tags)
        self.assertIn("waterski_cable", tags)
        self.assertNotIn("waterski_slalom", tags)
        self.assertNotIn("adaptive_waterski", tags)

    def test_hybrid_boat_plus_cable_keeps_boat_sports(self):
        tags = classify_disciplines(
            name="Take&Wake Konakovo",
            raw_disciplines="WAKESURF;WAKEBOARD;катер;реверс",
            candidate_kind="spot_or_club",
        )
        self.assertIn("cable_reverse", tags)
        self.assertIn("wakeboard_cable", tags)
        self.assertIn("wakesurf", tags)
        self.assertIn("wakeskim", tags)
        self.assertIn("wakeboard_boat", tags)
        self.assertNotIn("wakefoil", tags)
        self.assertNotIn("wakesurf_longboard", tags)

    def test_hybrid_spot_primary_prefers_boat_not_reverse(self):
        row = enrich_row_disciplines(
            {
                "name": "SecretSpot (WakeDivision)",
                "raw_disciplines": "WAKESURF;WAKEBOARD;катер;реверс",
                "entity_type": "spot",
            }
        )
        self.assertIn("cable_reverse", row["disciplines"])
        self.assertIn("wakeboard_boat", row["disciplines"])
        self.assertIn("wakesurf", row["disciplines"])
        # Pin icon must read as boat/surf club, not reverse-only amenity.
        self.assertIn(row["primary_discipline"], {"wakesurf", "wakeskim", "wakeboard_boat"})

    def test_cable_installation_primary_stays_reverse(self):
        row = enrich_row_disciplines(
            {
                "name": "WAKE52",
                "raw_disciplines": "CABLE_REVERSE;реверс",
                "entity_type": "cable_installation",
            }
        )
        self.assertEqual(row["primary_discipline"], "cable_reverse")

    def test_named_wake_park_defaults_to_cable_not_boat_family(self):
        tags = classify_disciplines(
            name="Orel Wake Park",
            raw_disciplines=None,
            candidate_kind="spot_or_club",
        )
        self.assertIn("cable_reverse", tags)
        self.assertIn("wakeboard_cable", tags)
        self.assertIn("waterski_cable", tags)
        for boat in ("wakesurf", "wakeskim", "wakesurf_longboard", "wakefoil", "wakeboard_boat"):
            self.assertNotIn(boat, tags)

    def test_unknown_name_does_not_invent_wakesurf_family(self):
        tags = classify_disciplines(
            name="Random Spot XYZ",
            raw_disciplines=None,
            candidate_kind="spot_or_club",
        )
        self.assertEqual(tags, [])

    def test_waterski_club_can_exclude_temporary_jump(self):
        tags = classify_disciplines(
            name="Loaded — Аксаково (р. Уча)",
            raw_disciplines=(
                "водные лыжи слалом;фигурное;waterski_slalom;waterski_tricks;"
                "без трамплина;трамплина временно нет;"
                "вейкборд за катером;wakeboard_boat;вейксерф;wakesurf;"
                "вейкским;лонгборд;вейкфоил;катер"
            ),
            candidate_kind="spot_or_club",
        )
        self.assertIn("waterski_slalom", tags)
        self.assertIn("waterski_tricks", tags)
        self.assertNotIn("waterski_jump", tags)
        self.assertIn("wakeboard_boat", tags)
        self.assertIn("wakesurf", tags)
        self.assertIn("wakesurf_longboard", tags)
        self.assertIn("wakefoil", tags)


if __name__ == "__main__":
    unittest.main()
