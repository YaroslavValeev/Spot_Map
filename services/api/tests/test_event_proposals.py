"""Event↔spot proposals — M02 contour (pending ≠ approved ≠ L2)."""

from __future__ import annotations

import unittest
from datetime import date
from uuid import UUID

from app.event_proposals.models import EventSpotDecideIn, EventSpotProposalIn
from app.event_proposals.store import EventProposalError, reset_store_for_tests

AKSAKOVO = UUID("7f20283a-7ef8-43f6-aa37-046447fcefe8")


class EventProposalTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = reset_store_for_tests()

    def test_create_pending_not_l2(self):
        p = self.store.create(
            EventSpotProposalIn(
                event_code="M02",
                event_start=date(2027, 6, 26),
                event_end=date(2027, 6, 27),
                spot_id=AKSAKOVO,
                public_label="Аксаково · Loaded р. Уча",
            )
        )
        self.assertEqual(p.status, "pending")
        self.assertFalse(p.l2_signal_allowed)

    def test_approve_requires_flag(self):
        p = self.store.create(
            EventSpotProposalIn(event_code="M02", spot_id=AKSAKOVO)
        )
        with self.assertRaises(EventProposalError):
            self.store.decide(
                p.proposal_id,
                EventSpotDecideIn(decision="approved", actor="owner", approve=False),
            )
        approved = self.store.decide(
            p.proposal_id,
            EventSpotDecideIn(
                decision="approved", actor="owner", approve=True, reason="human ok"
            ),
        )
        self.assertEqual(approved.status, "approved")
        self.assertTrue(approved.l2_signal_allowed)

    def test_m02_fixture_loads_pending(self):
        result = self.store.load_m02_fixture()
        self.assertTrue(result.get("ok"))
        rows = self.store.list(event_code="M02")
        self.assertGreaterEqual(len(rows), 1)
        self.assertEqual(rows[0].status, "pending")
        self.assertFalse(rows[0].l2_signal_allowed)

    def test_duplicate_blocked(self):
        self.store.create(EventSpotProposalIn(event_code="M02", spot_id=AKSAKOVO))
        with self.assertRaises(EventProposalError):
            self.store.create(EventSpotProposalIn(event_code="M02", spot_id=AKSAKOVO))

    def test_public_links_hide_pending(self):
        from app.event_proposals.router import public_link_payload

        pending = self.store.create(
            EventSpotProposalIn(event_code="M02", spot_id=AKSAKOVO)
        )
        self.assertFalse(pending.l2_signal_allowed)
        approved = self.store.create(
            EventSpotProposalIn(
                event_code="M99",
                spot_id=UUID("33f741d6-4872-4429-be12-e0c6b93f5ac1"),
            )
        )
        approved = self.store.decide(
            approved.proposal_id,
            EventSpotDecideIn(decision="approved", actor="owner", approve=True),
        )
        payload = public_link_payload(approved)
        self.assertEqual(payload["event_code"], "M99")
        self.assertTrue(payload["l2_signal_allowed"])
        approved_rows = self.store.list(status="approved")
        self.assertEqual(len(approved_rows), 1)
        self.assertEqual(approved_rows[0].event_code, "M99")
        pending_rows = self.store.list(status="pending")
        self.assertEqual(len(pending_rows), 1)


class ApiImportSmoke(unittest.TestCase):
    def test_router_importable(self):
        from app.event_proposals.router import public_router, router

        paths = {getattr(r, "path", None) for r in router.routes}
        self.assertIn("/v1/proposals/health", paths)
        self.assertIn("/v1/proposals", paths)
        public_paths = {getattr(r, "path", None) for r in public_router.routes}
        self.assertIn("/v1/public/event-spot-links", public_paths)


if __name__ == "__main__":
    unittest.main()