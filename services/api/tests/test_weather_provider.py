"""Unit tests for weather helpers (no live HTTP)."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from app import weather


class WeatherProviderTests(unittest.TestCase):
    def test_user_agent_contains_contact(self):
        # b57d982 preserved the production MyWave identity in the audit line.
        # Keep the exact prefix and configured contact; do not relax the test
        # to accept an unidentified UA merely because it contains "http".
        contact = "https://example.invalid/weather-contact ops@example.invalid"
        with patch.object(weather.settings, "weather_met_norway_contact", f"  {contact}  "):
            ua = weather.weather_user_agent()
        self.assertEqual(ua, f"MyWave-spot-map/0.4 ({contact})")

    def test_user_agent_default_contact(self):
        # Check the declared default rather than reading a local .env or
        # depending on whatever contact the test runner has configured.
        default_contact = type(weather.settings).model_fields["weather_met_norway_contact"].default
        self.assertIsInstance(default_contact, str)
        self.assertRegex(default_contact, r"(?:https?://[^\s]+|[^\s@]+@[^\s@]+\.[^\s@]+)")
        with patch.object(weather.settings, "weather_met_norway_contact", default_contact):
            self.assertEqual(weather.weather_user_agent(), f"MyWave-spot-map/0.4 ({default_contact})")

    def test_user_agent_empty_contact_uses_identifiable_fallback(self):
        default_contact = type(weather.settings).model_fields["weather_met_norway_contact"].default
        contact_tokens = default_contact.split()
        site = "https://mywavewake.ru"
        self.assertIn(site, contact_tokens)
        emails = [part for part in contact_tokens if "@" in part]
        self.assertEqual(len(emails), 1)
        self.assertRegex(emails[0], r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
        expected = f"MyWave-spot-map/0.4 (MyWave spot map {site} {emails[0]})"
        for contact in ("", " \t "):
            with self.subTest(contact=contact), patch.object(
                weather.settings, "weather_met_norway_contact", contact
            ):
                self.assertEqual(weather.weather_user_agent(), expected)

    @patch.object(weather.urllib.request, "urlopen")
    def test_http_json_sends_identifying_user_agent_without_live_http(self, urlopen):
        contact = "https://example.invalid/weather-contact"
        urlopen.return_value.__enter__.return_value.read.return_value = b'{"status":"ok"}'
        with patch.object(weather.settings, "weather_met_norway_contact", contact):
            result = weather._http_json("https://example.invalid/weather")
        self.assertEqual(result, {"status": "ok"})
        urlopen.assert_called_once()
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("User-agent"), f"MyWave-spot-map/0.4 ({contact})")

    def test_wind_layer_arrows_enabled(self):
        status = weather.wind_layer_status()
        self.assertTrue(status["enabled"])
        self.assertEqual(status["mode"], "arrows_grid")

    def test_empty_payload_no_fake_water(self):
        payload = weather.empty_weather_payload(reason="test")
        self.assertEqual(payload["water_status"], "no_measurement")
        self.assertIsNone(payload["water_c"])

    @patch.object(weather, "_fetch_met_norway")
    @patch.object(weather, "_fetch_open_meteo")
    def test_met_preferred(self, om, met):
        met.return_value = {
            "status": "ok",
            "provider": "met-norway",
            "attribution": "MET",
            "air_c": 1.0,
            "wind_mps": 2.0,
            "direction_from_deg": 90,
            "gust_mps": 3.0,
            "precipitation_mm": 0,
            "water_c": None,
            "water_status": "no_measurement",
            "water_reason": "x",
            "hourly": [],
            "observed_or_forecast_at": "t",
            "updated_at": "t",
            "reason": None,
            "cached": False,
            "license_note": "cc",
        }
        weather._CACHE.clear()
        out = weather.forecast_point(55.75, 37.62)
        self.assertEqual(out["provider"], "met-norway")
        met.assert_called_once()
        om.assert_not_called()

    @patch.object(weather, "_fetch_met_norway", side_effect=RuntimeError("down"))
    @patch.object(weather, "_fetch_open_meteo")
    def test_fallback_open_meteo(self, om, met):
        om.return_value = {
            "status": "ok",
            "provider": "open-meteo",
            "attribution": "OM",
            "air_c": 2.0,
            "wind_mps": 1.0,
            "direction_from_deg": 10,
            "gust_mps": None,
            "precipitation_mm": 0,
            "water_c": None,
            "water_status": "no_measurement",
            "water_reason": "x",
            "hourly": [],
            "observed_or_forecast_at": "t",
            "updated_at": "t",
            "reason": None,
            "cached": False,
            "license_note": "cc",
        }
        weather._CACHE.clear()
        out = weather.forecast_point(55.75, 37.62)
        self.assertEqual(out["provider"], "open-meteo")
        om.assert_called_once()


if __name__ == "__main__":
    unittest.main()
