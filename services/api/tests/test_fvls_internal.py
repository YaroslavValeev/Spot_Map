import copy
import unittest
from contextlib import contextmanager
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


class FakeDatabase:
    def __init__(self, spot, installation):
        self.spot = spot
        self.installation = installation
        self.current = {}
        self.history = {}
        self.outbox = []
        self.fail_outbox = False
        self.result = None

    @contextmanager
    def transaction(self):
        before = copy.deepcopy((self.current, self.history, self.outbox))
        try:
            yield
        except Exception:
            self.current, self.history, self.outbox = before
            raise

    @contextmanager
    def cursor(self):
        yield self

    def execute(self, query, params):
        sql = " ".join(query.split())
        self.result = None
        if "pg_advisory_xact_lock" in sql:
            return
        if sql.startswith("SELECT revision, snapshot"):
            rows = self.history.get(str(params[0]), [])
            self.result = (rows[-1]["revision"], rows[-1]) if rows else None
        elif sql.startswith("SELECT snapshot"):
            rows = self.history.get(str(params[0]), [])
            if "AND revision=%s" in sql:
                match = next((row for row in rows if row["revision"] == params[1]), None)
                self.result = (match,) if match else None
            else:
                self.result = [(row,) for row in rows] if "ORDER BY revision" in sql and "DESC" not in sql else ((rows[-1],) if rows else None)
        elif sql.startswith("SELECT revision, topic, payload FROM fvls_place_outbox"):
            matching = [
                (row["revision"], "spotmap.event.place.changed.v1", row)
                for row in self.outbox
                if row["event_id"] == str(params[0]) and row["revision"] > params[1]
            ]
            self.result = matching[:params[2]]
        elif sql.startswith("SELECT 1 FROM spots"):
            self.result = (1,) if params[0] == self.spot else None
        elif sql.startswith("SELECT 1 FROM cable_installations"):
            self.result = (1,) if params == (self.installation, self.spot) else None
        elif sql.startswith("INSERT INTO fvls_place_proposals"):
            self.current[str(params[0])] = params[7]
        elif sql.startswith("INSERT INTO fvls_place_proposal_history"):
            self.history.setdefault(str(params[0]), []).append(params[2].obj)
        elif sql.startswith("INSERT INTO fvls_place_outbox"):
            if self.fail_outbox:
                raise RuntimeError("synthetic outbox failure")
            self.outbox.append(params[3].obj)
        else:
            raise AssertionError(sql)

    def fetchone(self):
        return self.result

    def fetchall(self):
        return self.result


class InternalPlaceTests(unittest.TestCase):
    def setUp(self):
        self.event, self.spot, self.installation = uuid4(), uuid4(), uuid4()
        self.db = FakeDatabase(self.spot, self.installation)
        self.client = TestClient(app)
        self.path = f"/v1/internal/fvls/events/{self.event}/place"
        self.body = {
            "spot_id": str(self.spot), "club_id": None,
            "installation_id": str(self.installation), "disciplines": ["wakeboard_cable"],
            "verification_status": "unverified", "usage_status": "proposed", "revision": 1,
        }
        self.auth = {"Authorization": "Bearer test-only-credential"}
        self.settings = patch("app.fvls_internal.settings.fvls_integration_token", "test-only-credential")
        self.settings.start()
        self.addCleanup(self.settings.stop)
        scope = patch("app.fvls_internal.settings.fvls_write_event_ids", str(self.event))
        scope.start()
        self.addCleanup(scope.stop)

        @contextmanager
        def connection():
            yield self.db
        self.connection = patch("app.fvls_internal.get_connection", connection)
        self.connection.start()
        self.addCleanup(self.connection.stop)

    def test_auth_and_minimal_projection(self):
        self.assertEqual(self.client.get(self.path).status_code, 401)
        self.assertEqual(self.client.get(self.path, headers={"Authorization": "Bearer wrong"}).status_code, 401)
        result = self.client.put(self.path, json=self.body, headers=self.auth)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(self.client.get(self.path, headers=self.auth).json()["spot_id"], str(self.spot))
        self.assertNotIn("address", result.json())
        self.assertEqual(self.db.outbox[0]["requires_review"], ["calendar", "champ", "economics"])

    def test_idempotency_history_and_revision_conflict(self):
        self.assertEqual(self.client.put(self.path, json=self.body, headers=self.auth).status_code, 200)
        self.assertEqual(self.client.put(self.path, json=self.body, headers=self.auth).status_code, 200)
        changed = {**self.body, "usage_status": "reviewing"}
        self.assertEqual(self.client.put(self.path, json=changed, headers=self.auth).status_code, 409)
        changed["revision"] = 2
        self.assertEqual(self.client.put(self.path, json=changed, headers=self.auth).status_code, 200)
        self.assertEqual(len(self.client.get(self.path + "/history", headers=self.auth).json()), 2)
        self.assertEqual(len(self.db.outbox), 2)

    def test_rejects_unknown_spot_installation_and_illegal_initial_state(self):
        for change, code in [({"spot_id": str(uuid4())}, 404), ({"installation_id": str(uuid4())}, 409),
                             ({"revision": 2}, 409)]:
            self.assertEqual(self.client.put(self.path, json={**self.body, **change}, headers=self.auth).status_code, code)
        self.assertEqual(self.db.history, {})

    def test_failure_rolls_back_all_writes(self):
        self.db.fail_outbox = True
        with self.assertRaises(RuntimeError):
            self.client.put(self.path, json=self.body, headers=self.auth)
        self.assertEqual((self.db.current, self.db.history, self.db.outbox), ({}, {}, []))

    def test_disabled_and_extra_fields(self):
        with patch("app.fvls_internal.settings.fvls_integration_token", ""):
            self.assertEqual(self.client.get(self.path, headers=self.auth).status_code, 403)
        self.assertEqual(self.client.put(self.path, json={**self.body, "address": "private"}, headers=self.auth).status_code, 422)

    def test_scoped_read_only_feed_pagination_and_credentials(self):
        self.assertEqual(self.client.put(self.path, json=self.body, headers=self.auth).status_code, 200)
        second = {**self.body, "revision": 2, "usage_status": "reviewing"}
        self.assertEqual(self.client.put(self.path, json=second, headers=self.auth).status_code, 200)
        feed = self.path + "/changes"
        self.assertEqual(self.client.get(feed, headers=self.auth).status_code, 403)
        with patch("app.fvls_internal.settings.fvls_feed_token", "test-only-credential"), patch(
            "app.fvls_internal.settings.fvls_feed_event_ids", str(self.event)
        ):
            self.assertEqual(self.client.get(feed, headers=self.auth).status_code, 403)
            self.assertEqual(self.client.put(self.path, json=second, headers=self.auth).status_code, 403)
        with patch("app.fvls_internal.settings.fvls_feed_token", "feed-test"), patch(
            "app.fvls_internal.settings.fvls_feed_event_ids", str(self.event)
        ):
            self.assertEqual(self.client.get(feed, headers=self.auth).status_code, 401)
            headers = {"Authorization": "Bearer feed-test"}
            first = self.client.get(feed, headers=headers, params={"limit": 1})
            self.assertEqual(first.status_code, 200)
            self.assertEqual([x["revision"] for x in first.json()["items"]], [1])
            self.assertEqual(self.client.get(feed, headers=headers, params={"after_revision": 1}).json()["items"][0]["revision"], 2)
            self.assertEqual(self.client.get(feed, headers=headers, params={"after_revision": 2}).json()["items"], [])
            other = f"/v1/internal/fvls/events/{uuid4()}/place/changes"
            self.assertEqual(self.client.get(other, headers=headers).status_code, 403)
            self.assertEqual(self.client.put(self.path, json=second, headers=headers).status_code, 401)

    def test_scoped_snapshots_and_confirmation(self):
        self.assertEqual(self.client.put(self.path, json=self.body, headers=self.auth).status_code, 200)
        next_body = {**self.body, "revision": 2, "usage_status": "negotiating"}
        self.assertEqual(self.client.put(self.path, json=next_body, headers=self.auth).status_code, 200)
        other = f"/v1/internal/fvls/events/{uuid4()}/place"
        self.assertEqual(self.client.put(other, json=self.body, headers=self.auth).status_code, 403)
        self.assertEqual(self.client.get(other, headers=self.auth).status_code, 403)
        with patch("app.fvls_internal.settings.fvls_feed_token", "feed-test"), patch(
            "app.fvls_internal.settings.fvls_feed_event_ids", str(self.event)
        ):
            feed_auth = {"Authorization": "Bearer feed-test"}
            self.assertEqual(self.client.get(self.path + "/revisions/1", headers=feed_auth).json()["revision"], 1)
            self.assertEqual(self.client.get(self.path + "/revisions/3", headers=feed_auth).status_code, 404)
            self.assertEqual(self.client.get(other + "/revisions/1", headers=feed_auth).status_code, 403)
            self.assertEqual(self.client.put(self.path, json=next_body, headers=feed_auth).status_code, 401)
        confirmed = {**next_body, "revision": 3, "usage_status": "confirmed", "verification_status": "verified", "confirmation_reference": "agreement-001"}
        self.assertEqual(self.client.put(self.path, json=confirmed, headers=self.auth).status_code, 403)
        with patch("app.fvls_internal.settings.fvls_confirmation_token", "confirm-test"), patch(
            "app.fvls_internal.settings.fvls_confirmation_event_ids", str(self.event)
        ), patch("app.fvls_internal.settings.fvls_confirmation_actor_id", "service-reviewer"):
            auth = {"Authorization": "Bearer confirm-test"}
            self.assertEqual(self.client.put(self.path, json={**confirmed, "confirmation_reference": None}, headers=auth).status_code, 422)
            result = self.client.put(self.path, json=confirmed, headers=auth)
            self.assertEqual(result.status_code, 200, result.text)
            self.assertEqual(result.json()["confirmed_by"], "service-reviewer")
            self.assertEqual(self.client.put(self.path, json=confirmed, headers=auth).status_code, 200)
            self.assertEqual(self.client.put(other, json=confirmed, headers=auth).status_code, 403)
        self.assertEqual(len(self.db.outbox), 3)

    def test_unverifiable_club_and_invalid_disciplines_fail_closed(self):
        for change in ({"club_id": str(uuid4())}, {"disciplines": ["not-a-discipline"]}, {"disciplines": ["wakeboard_cable", "wakeboard_cable"]}):
            self.assertEqual(self.client.put(self.path, json={**self.body, **change}, headers=self.auth).status_code, 422)
        self.assertEqual(self.db.history, {})
        with patch("app.fvls_internal.settings.fvls_write_event_ids", ""):
            self.assertEqual(self.client.put(self.path, json=self.body, headers=self.auth).status_code, 403)


if __name__ == "__main__":
    unittest.main()
