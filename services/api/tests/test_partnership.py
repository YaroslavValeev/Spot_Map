"""Partnership Registry — status machine + anti-rules (ADR-007)."""

from __future__ import annotations

import unittest
from datetime import date
from uuid import uuid4

from app.partnership.models import ContractIn, OrganizationIn, StatusChangeIn, UsageIn
from app.partnership.status import (
    allows_economy_export,
    assert_transition,
    can_transition,
    is_binding_contract,
)
from app.partnership.store import PartnershipStore, reset_store_for_tests


class StatusMachineTests(unittest.TestCase):
    def test_preliminary_not_active_shortcut(self):
        self.assertFalse(can_transition("PRELIMINARY", "ACTIVE"))
        with self.assertRaises(Exception):
            assert_transition("PRELIMINARY", "ACTIVE")

    def test_negotiation_to_contracted_ok(self):
        assert_transition("NEGOTIATION", "CONTRACTED")

    def test_discovered_cannot_jump_to_contracted(self):
        self.assertFalse(can_transition("DISCOVERED", "CONTRACTED"))

    def test_binding_and_economy_flags(self):
        self.assertFalse(is_binding_contract("PRELIMINARY"))
        self.assertTrue(is_binding_contract("CONTRACTED"))
        self.assertFalse(allows_economy_export("PRELIMINARY", preliminary_only=True))
        self.assertTrue(allows_economy_export("ACTIVE", preliminary_only=False))


class StoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = reset_store_for_tests()

    def test_preliminary_contract_cannot_be_active(self):
        org = self.store.create_organization(
            OrganizationIn(legal_name="Test Org", partner_status="PRELIMINARY")
        )
        with self.assertRaises(Exception):
            self.store.create_contract(
                ContractIn(
                    organization_id=org.organization_id,
                    title="Bad",
                    partner_status="ACTIVE",
                    valid_from=date(2026, 1, 1),
                    preliminary_only=True,
                )
            )

    def test_contracted_requires_approve(self):
        org = self.store.create_organization(
            OrganizationIn(legal_name="Org2", partner_status="NEGOTIATION")
        )
        c = self.store.create_contract(
            ContractIn(
                organization_id=org.organization_id,
                title="Hours",
                partner_status="NEGOTIATION",
                valid_from=date(2026, 1, 1),
            )
        )
        with self.assertRaises(Exception):
            self.store.change_contract_status(
                c.contract_id,
                new_status="CONTRACTED",
                reason="signed",
                actor="owner",
                approve=False,
            )
        updated = self.store.change_contract_status(
            c.contract_id,
            new_status="CONTRACTED",
            reason="signed PDF archived",
            actor="owner",
            approve=True,
        )
        self.assertEqual(updated.partner_status, "CONTRACTED")
        self.assertIsNotNone(updated.approved_at)

    def test_usage_missing_not_zero_blocks_economy(self):
        org = self.store.create_organization(
            OrganizationIn(legal_name="Org3", partner_status="NEGOTIATION")
        )
        c = self.store.create_contract(
            ContractIn(
                organization_id=org.organization_id,
                title="Hours",
                partner_status="NEGOTIATION",
                valid_from=date(2026, 1, 1),
            )
        )
        c = self.store.change_contract_status(
            c.contract_id,
            new_status="CONTRACTED",
            reason="ok",
            actor="owner",
            approve=True,
        )
        u = self.store.add_usage(
            UsageIn(contract_id=c.contract_id, booked_qty=2.0, used_qty=None)
        )
        with self.assertRaises(Exception):
            self.store.export_usage_to_economy(u.usage_id)
        u2 = self.store.add_usage(
            UsageIn(contract_id=c.contract_id, booked_qty=2.0, used_qty=1.5)
        )
        exported = self.store.export_usage_to_economy(u2.usage_id)
        self.assertTrue(exported.economy_exported)

    def test_pilot_fixtures_load(self):
        result = self.store.load_pilot_fixtures()
        self.assertTrue(result.get("ok"))
        self.assertGreaterEqual(result.get("loaded", 0), 4)
        # None of the pilots may be CONTRACTED/ACTIVE (no real contracts)
        for c in self.store.contracts.values():
            self.assertNotIn(c.partner_status, {"CONTRACTED", "ACTIVE"})
        # Aksakovo spot linked
        aks = [
            c
            for c in self.store.contracts.values()
            if any(
                str(s) == "7f20283a-7ef8-43f6-aa37-046447fcefe8" for s in c.spot_ids
            )
        ]
        self.assertEqual(len(aks), 1)
        self.assertIn("M02", aks[0].federation_calendar_event_ids)

    def test_expiry_list(self):
        org = self.store.create_organization(OrganizationIn(legal_name="Org4"))
        self.store.create_contract(
            ContractIn(
                organization_id=org.organization_id,
                title="Soon",
                partner_status="PRELIMINARY",
                valid_from=date(2026, 1, 1),
                valid_to=date(2026, 12, 20),
                preliminary_only=True,
            )
        )
        items = self.store.list_expiring(within_days=400, today=date(2026, 12, 15))
        self.assertTrue(any(i.title == "Soon" for i in items))


class ApiImportSmoke(unittest.TestCase):
    def test_router_importable(self):
        from app.partnership.router import router

        paths = {getattr(r, "path", None) for r in router.routes}
        self.assertIn("/v1/partners/health", paths)
        self.assertIn("/v1/partners/by-entity", paths)

    def test_economy_webhook_noop_without_url(self):
        from uuid import uuid4

        from app.partnership.economy_webhook import maybe_post_economy_export

        result = maybe_post_economy_export(
            usage_id=uuid4(),
            contract_id=uuid4(),
            used_qty=1.0,
            partner_status="ACTIVE",
        )
        self.assertFalse(result.get("attempted"))


if __name__ == "__main__":
    unittest.main()
