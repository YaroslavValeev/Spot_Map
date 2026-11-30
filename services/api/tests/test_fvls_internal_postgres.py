"""Integration test; FVLS_TEST_DATABASE_URL must point to a disposable database."""
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import psycopg
from fastapi.testclient import TestClient

from app.main import app


@unittest.skipUnless(os.environ.get("FVLS_TEST_DATABASE_URL"), "Disposable PostgreSQL not configured")
class PostgresIntegrationTests(unittest.TestCase):
    def test_revision_concurrency_and_history(self):
        url = os.environ["FVLS_TEST_DATABASE_URL"]
        migration = Path(os.environ["FVLS_TEST_MIGRATION"]).read_text(encoding="utf-8")
        spot, event, new_event, failing_event = uuid4(), uuid4(), uuid4(), uuid4()
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute("CREATE TABLE spots (id uuid PRIMARY KEY)")
            conn.execute("CREATE TABLE cable_installations (id uuid PRIMARY KEY, spot_id uuid REFERENCES spots(id))")
            conn.execute(migration)
            conn.execute("INSERT INTO spots(id) VALUES (%s)", (spot,))
        path = f"/v1/internal/fvls/events/{event}/place"
        body = {"spot_id": str(spot), "disciplines": ["wakeboard_cable"],
                "verification_status": "unverified", "usage_status": "proposed", "revision": 1}
        headers = {"Authorization": "Bearer test-only-credential"}
        with patch("app.fvls_internal.settings.database_url", url), patch(
            "app.fvls_internal.settings.fvls_integration_token", "test-only-credential"
        ), patch("app.fvls_internal.settings.fvls_write_event_ids", ",".join(map(str, (event, new_event, failing_event)))):
            with TestClient(app) as client:
                self.assertEqual(client.put(path, json=body, headers=headers).status_code, 200)

                def update(status):
                    payload = {**body, "revision": 2, "usage_status": status}
                    return client.put(path, json=payload, headers=headers).status_code

                with ThreadPoolExecutor(max_workers=2) as executor:
                    first = executor.submit(update, "reviewing")
                    second = executor.submit(update, "negotiating")
                    self.assertEqual(sorted([first.result(), second.result()]), [200, 409])
                self.assertEqual(len(client.get(path + "/history", headers=headers).json()), 2)
                new_path = f"/v1/internal/fvls/events/{new_event}/place"
                with ThreadPoolExecutor(max_workers=2) as executor:
                    first = executor.submit(client.put, new_path, json=body, headers=headers)
                    second = executor.submit(client.put, new_path, json=body, headers=headers)
                    self.assertEqual([first.result().status_code, second.result().status_code], [200, 200])
                self.assertEqual(len(client.get(new_path + "/history", headers=headers).json()), 1)
                with patch("app.fvls_internal.settings.fvls_feed_token", "feed-test"), patch(
                    "app.fvls_internal.settings.fvls_feed_event_ids", str(event)
                ):
                    feed_headers = {"Authorization": "Bearer feed-test"}
                    feed = client.get(path + "/changes", headers=feed_headers, params={"limit": 1})
                    self.assertEqual(feed.status_code, 200)
                    self.assertEqual([item["revision"] for item in feed.json()["items"]], [1])
                    second_page = client.get(path + "/changes", headers=feed_headers, params={"after_revision": 1})
                    self.assertEqual([item["revision"] for item in second_page.json()["items"]], [2])
                    self.assertEqual(client.get(new_path + "/changes", headers=feed_headers).status_code, 403)
                    self.assertEqual(client.get(path + "/revisions/1", headers=feed_headers).json()["revision"], 1)
                    self.assertEqual(client.get(path + "/revisions/3", headers=feed_headers).status_code, 404)

                failing_path = f"/v1/internal/fvls/events/{failing_event}/place"
                with psycopg.connect(url, autocommit=True) as conn:
                    conn.execute("""
                        CREATE FUNCTION reject_synthetic_outbox() RETURNS trigger AS $$
                        BEGIN RAISE EXCEPTION 'synthetic outbox failure'; END;
                        $$ LANGUAGE plpgsql
                    """)
                    conn.execute("""
                        CREATE TRIGGER reject_synthetic_outbox
                        BEFORE INSERT ON fvls_place_outbox
                        FOR EACH ROW EXECUTE FUNCTION reject_synthetic_outbox()
                    """)
                try:
                    with self.assertRaises(psycopg.Error):
                        client.put(failing_path, json=body, headers=headers)
                finally:
                    with psycopg.connect(url, autocommit=True) as conn:
                        conn.execute("DROP TRIGGER reject_synthetic_outbox ON fvls_place_outbox")
                        conn.execute("DROP FUNCTION reject_synthetic_outbox()")
                with psycopg.connect(url) as conn:
                    for table in ("fvls_place_proposals", "fvls_place_proposal_history", "fvls_place_outbox"):
                        count = conn.execute(
                            f"SELECT count(*) FROM {table} WHERE event_id=%s", (failing_event,)
                        ).fetchone()[0]
                        self.assertEqual(count, 0)
        with psycopg.connect(url) as conn:
            self.assertEqual(conn.execute("SELECT count(*) FROM fvls_place_outbox").fetchone()[0], 3)


if __name__ == "__main__":
    unittest.main()
