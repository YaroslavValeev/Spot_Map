"""In-memory Partnership Registry store (draft). Not SpotMap PostGIS."""

from __future__ import annotations

import json
import threading
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from .models import (
    CapacityIn,
    CapacityPool,
    Contract,
    ContractIn,
    ExpiryItem,
    Organization,
    OrganizationIn,
    SafetyDoc,
    SafetyDocIn,
    UsageIn,
    UsageLedgerEntry,
)
from .status import (
    PartnerStatusError,
    allows_economy_export,
    assert_transition,
    is_binding_contract,
)

# services/api/fixtures/…  (app/partnership → parents[2] == api)
_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "partnership_pilots_v0.json"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class PartnershipStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.organizations: dict[UUID, Organization] = {}
        self.contracts: dict[UUID, Contract] = {}
        self.capacities: dict[UUID, CapacityPool] = {}
        self.usages: dict[UUID, UsageLedgerEntry] = {}
        self.safety_docs: dict[UUID, SafetyDoc] = {}
        self.audit: list[dict] = []

    def _audit(self, action: str, **payload: object) -> None:
        self.audit.append({"at": _utcnow().isoformat(), "action": action, **payload})

    def create_organization(self, body: OrganizationIn) -> Organization:
        with self._lock:
            oid = uuid4()
            now = _utcnow()
            org = Organization(organization_id=oid, created_at=now, updated_at=now, **body.model_dump())
            self.organizations[oid] = org
            self._audit("organization.create", organization_id=str(oid), status=org.partner_status)
            return org

    def create_contract(self, body: ContractIn) -> Contract:
        with self._lock:
            if body.organization_id not in self.organizations:
                raise KeyError("organization not found")
            if body.preliminary_only and body.partner_status in {"CONTRACTED", "ACTIVE"}:
                raise PartnerStatusError(
                    "preliminary_only cannot be CONTRACTED/ACTIVE — negotiations ≠ signed contract"
                )
            if body.partner_status == "ACTIVE" and body.preliminary_only:
                raise PartnerStatusError("ACTIVE forbidden while preliminary_only")
            cid = uuid4()
            now = _utcnow()
            contract = Contract(contract_id=cid, created_at=now, updated_at=now, **body.model_dump())
            self.contracts[cid] = contract
            self._audit(
                "contract.create",
                contract_id=str(cid),
                status=contract.partner_status,
                preliminary_only=contract.preliminary_only,
            )
            return contract

    def change_contract_status(
        self,
        contract_id: UUID,
        *,
        new_status: str,
        reason: str,
        actor: str,
        approve: bool = False,
    ) -> Contract:
        with self._lock:
            c = self.contracts.get(contract_id)
            if not c:
                raise KeyError("contract not found")
            assert_transition(c.partner_status, new_status)
            if new_status in {"CONTRACTED", "ACTIVE"} and c.preliminary_only:
                raise PartnerStatusError(
                    "clear preliminary_only / replace with signed contract before CONTRACTED/ACTIVE"
                )
            if new_status == "ACTIVE" and not approve:
                raise PartnerStatusError("ACTIVE requires human approve=true")
            if new_status == "CONTRACTED" and not approve:
                raise PartnerStatusError("CONTRACTED requires human approve=true")

            data = c.model_dump()
            data["partner_status"] = new_status
            data["updated_at"] = _utcnow()
            if approve and new_status in {"CONTRACTED", "ACTIVE"}:
                data["approved_at"] = _utcnow()
                data["approved_by"] = actor
            updated = Contract(**data)
            self.contracts[contract_id] = updated
            self._audit(
                "contract.status",
                contract_id=str(contract_id),
                from_status=c.partner_status,
                to_status=new_status,
                reason=reason,
                actor=actor,
                approve=approve,
            )
            # Keep org status at least as far as contract when binding
            org = self.organizations.get(c.organization_id)
            if org and is_binding_contract(new_status):
                odata = org.model_dump()
                if can_bump_org(org.partner_status, new_status):
                    odata["partner_status"] = new_status
                    odata["updated_at"] = _utcnow()
                    self.organizations[org.organization_id] = Organization(**odata)
            return updated

    def add_capacity(self, body: CapacityIn) -> CapacityPool:
        with self._lock:
            if body.contract_id not in self.contracts:
                raise KeyError("contract not found")
            cap_id = uuid4()
            pool = CapacityPool(capacity_id=cap_id, created_at=_utcnow(), **body.model_dump())
            self.capacities[cap_id] = pool
            self._audit("capacity.create", capacity_id=str(cap_id), contract_id=str(body.contract_id))
            return pool

    def add_usage(self, body: UsageIn) -> UsageLedgerEntry:
        with self._lock:
            c = self.contracts.get(body.contract_id)
            if not c:
                raise KeyError("contract not found")
            if body.capacity_id and body.capacity_id not in self.capacities:
                raise KeyError("capacity not found")
            # missing ≠ zero: allow nulls; do not coerce
            uid = uuid4()
            entry = UsageLedgerEntry(
                usage_id=uid,
                created_at=_utcnow(),
                economy_exported=False,
                **body.model_dump(),
            )
            self.usages[uid] = entry
            self._audit(
                "usage.create",
                usage_id=str(uid),
                contract_id=str(body.contract_id),
                booked_qty=body.booked_qty,
                used_qty=body.used_qty,
            )
            return entry

    def export_usage_to_economy(self, usage_id: UUID) -> UsageLedgerEntry:
        with self._lock:
            u = self.usages.get(usage_id)
            if not u:
                raise KeyError("usage not found")
            c = self.contracts[u.contract_id]
            if not allows_economy_export(c.partner_status, preliminary_only=c.preliminary_only):
                raise PartnerStatusError(
                    "economy export only for CONTRACTED/ACTIVE non-preliminary contracts"
                )
            if u.used_qty is None:
                raise PartnerStatusError("cannot export usage with unknown used_qty (missing ≠ 0)")
            data = u.model_dump()
            data["economy_exported"] = True
            updated = UsageLedgerEntry(**data)
            self.usages[usage_id] = updated
            from .economy_webhook import maybe_post_economy_export

            webhook = maybe_post_economy_export(
                usage_id=usage_id,
                contract_id=u.contract_id,
                used_qty=u.used_qty,
                partner_status=c.partner_status,
            )
            self._audit(
                "usage.economy_export",
                usage_id=str(usage_id),
                used_qty=u.used_qty,
                webhook=webhook,
            )
            return updated

    def add_safety_doc(self, body: SafetyDocIn) -> SafetyDoc:
        with self._lock:
            sid = uuid4()
            doc = SafetyDoc(safety_doc_id=sid, created_at=_utcnow(), **body.model_dump())
            self.safety_docs[sid] = doc
            self._audit("safety.create", safety_doc_id=str(sid))
            return doc

    def list_expiring(self, *, within_days: int = 60, today: date | None = None) -> list[ExpiryItem]:
        today = today or date.today()
        out: list[ExpiryItem] = []
        with self._lock:
            for c in self.contracts.values():
                if not c.valid_to:
                    continue
                days = (c.valid_to - today).days
                if 0 <= days <= within_days:
                    out.append(
                        ExpiryItem(
                            contract_id=c.contract_id,
                            title=c.title,
                            partner_status=c.partner_status,
                            valid_to=c.valid_to,
                            days_remaining=days,
                        )
                    )
        return sorted(out, key=lambda x: x.days_remaining)

    def load_pilot_fixtures(self, path: Path | None = None) -> dict:
        """Load synthetic pilot cards (marked). Idempotent by fingerprint in notes."""
        path = path or _FIXTURES
        if not path.is_file():
            return {"loaded": 0, "path": str(path), "ok": False}
        raw = json.loads(path.read_text(encoding="utf-8"))
        loaded = 0
        with self._lock:
            # skip if already seeded
            if any("pilot_fixture_v0" in (c.notes or "") for c in self.contracts.values()):
                return {"loaded": 0, "skipped": True, "ok": True}
        for item in raw.get("pilots", []):
            org = self.create_organization(OrganizationIn(**item["organization"]))
            contract_body = dict(item["contract"])
            contract_body["organization_id"] = org.organization_id
            # parse UUIDs in lists
            for key in ("spot_ids", "club_ids", "installation_ids", "boat_ids"):
                contract_body[key] = [UUID(x) for x in contract_body.get(key, [])]
            contract_body["notes"] = (
                (contract_body.get("notes") or "") + " | pilot_fixture_v0"
            ).strip(" |")
            if isinstance(contract_body.get("valid_from"), str):
                contract_body["valid_from"] = date.fromisoformat(contract_body["valid_from"])
            if contract_body.get("valid_to"):
                contract_body["valid_to"] = date.fromisoformat(contract_body["valid_to"])
            contract = self.create_contract(ContractIn(**contract_body))
            for cap in item.get("capacities", []):
                self.add_capacity(
                    CapacityIn(contract_id=contract.contract_id, **cap)
                )
            for safety in item.get("safety_docs", []):
                payload = dict(safety)
                if payload.get("spot_id"):
                    payload["spot_id"] = UUID(payload["spot_id"])
                if payload.get("installation_id"):
                    payload["installation_id"] = UUID(payload["installation_id"])
                payload["contract_id"] = contract.contract_id
                self.add_safety_doc(SafetyDocIn(**payload))
            loaded += 1
        return {"loaded": loaded, "path": str(path), "ok": True, "synthetic": True}


def can_bump_org(current: str, contract_status: str) -> bool:
    order = [
        "DISCOVERED",
        "CONTACTED",
        "NEGOTIATION",
        "PRELIMINARY",
        "CONTRACTED",
        "ACTIVE",
    ]
    if current in {"SUSPENDED", "TERMINATED"}:
        return False
    try:
        return order.index(contract_status) >= order.index(current)
    except ValueError:
        return False


_STORE: PartnershipStore | object | None = None


def get_store():
    """Return memory or Postgres store based on settings."""
    global _STORE
    if _STORE is None:
        from ..config import settings

        if settings.partnership_use_postgres:
            from .pg_store import PgPartnershipStore

            pg = PgPartnershipStore()
            try:
                pg.ensure_schema()
                pg.load_pilot_fixtures()
                _STORE = pg
            except Exception:
                # Fall back to memory if tables missing / DB down (local/dev).
                mem = PartnershipStore()
                mem.load_pilot_fixtures()
                _STORE = mem
        else:
            _STORE = PartnershipStore()
            _STORE.load_pilot_fixtures()
    return _STORE


def reset_store_for_tests() -> PartnershipStore:
    global _STORE
    _STORE = PartnershipStore()
    return _STORE
