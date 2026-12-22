"""Postgres-backed Partnership Registry (ADR-007). Separate tables; not map pins."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from ..db import get_connection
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
from .status import PartnerStatusError, assert_transition, allows_economy_export, is_binding_contract
from .store import can_bump_org

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "partnership_pilots_v0.json"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_uuid_list(vals: list | None) -> list[UUID]:
    return [UUID(str(x)) for x in (vals or [])]


class PgPartnershipStore:
    """Persists federation_* tables. Does not touch spots/map publication."""

    def __init__(self) -> None:
        self.audit: list[dict] = []

    def _audit(self, action: str, **payload: object) -> None:
        self.audit.append({"at": _utcnow().isoformat(), "action": action, **payload})

    def ensure_schema(self) -> None:
        # Tables created by migration 005; no-op probe.
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT to_regclass('public.federation_organizations') IS NOT NULL"
                )
                ok = cur.fetchone()[0]
            if not ok:
                raise RuntimeError(
                    "federation_organizations missing — apply migration 005 first"
                )

    def create_organization(self, body: OrganizationIn) -> Organization:
        oid = uuid4()
        now = _utcnow()
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO federation_organizations (
                      organization_id, legal_name, brand_name, inn, ogrn, org_kind,
                      partner_status, notes, created_at, updated_at
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (
                        str(oid),
                        body.legal_name,
                        body.brand_name,
                        body.inn,
                        body.ogrn,
                        body.org_kind,
                        body.partner_status,
                        body.notes,
                        now,
                        now,
                    ),
                )
            conn.commit()
        self._audit("organization.create", organization_id=str(oid))
        return Organization(
            organization_id=oid, created_at=now, updated_at=now, **body.model_dump()
        )

    def _get_org(self, organization_id: UUID) -> Organization | None:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT organization_id, legal_name, brand_name, inn, ogrn, org_kind,
                           partner_status, notes, created_at, updated_at
                    FROM federation_organizations WHERE organization_id=%s
                    """,
                    (str(organization_id),),
                )
                row = cur.fetchone()
        if not row:
            return None
        return Organization(
            organization_id=UUID(str(row[0])),
            legal_name=row[1],
            brand_name=row[2],
            inn=row[3],
            ogrn=row[4],
            org_kind=row[5],
            partner_status=row[6],
            notes=row[7],
            spotmap_club_ids=[],
            created_at=row[8],
            updated_at=row[9],
        )

    @property
    def organizations(self) -> dict[UUID, Organization]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT organization_id, legal_name, brand_name, inn, ogrn, org_kind,
                           partner_status, notes, created_at, updated_at
                    FROM federation_organizations
                    """
                )
                rows = cur.fetchall()
        out: dict[UUID, Organization] = {}
        for row in rows:
            oid = UUID(str(row[0]))
            out[oid] = Organization(
                organization_id=oid,
                legal_name=row[1],
                brand_name=row[2],
                inn=row[3],
                ogrn=row[4],
                org_kind=row[5],
                partner_status=row[6],
                notes=row[7],
                spotmap_club_ids=[],
                created_at=row[8],
                updated_at=row[9],
            )
        return out

    def create_contract(self, body: ContractIn) -> Contract:
        if self._get_org(body.organization_id) is None:
            raise KeyError("organization not found")
        if body.preliminary_only and body.partner_status in {"CONTRACTED", "ACTIVE"}:
            raise PartnerStatusError(
                "preliminary_only cannot be CONTRACTED/ACTIVE — negotiations ≠ signed contract"
            )
        cid = uuid4()
        now = _utcnow()
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO federation_contracts (
                      contract_id, organization_id, title, contract_type, partner_status,
                      preliminary_only, valid_from, valid_to, notes, created_at, updated_at
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (
                        str(cid),
                        str(body.organization_id),
                        body.title,
                        body.contract_type,
                        body.partner_status,
                        body.preliminary_only,
                        body.valid_from,
                        body.valid_to,
                        body.notes,
                        now,
                        now,
                    ),
                )
                for sid in body.spot_ids:
                    cur.execute(
                        "INSERT INTO federation_contract_spots (contract_id, spot_id) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                        (str(cid), str(sid)),
                    )
                for iid in body.installation_ids:
                    cur.execute(
                        "INSERT INTO federation_contract_installations (contract_id, installation_id) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                        (str(cid), str(iid)),
                    )
            conn.commit()
        self._audit("contract.create", contract_id=str(cid), status=body.partner_status)
        return Contract(
            contract_id=cid, created_at=now, updated_at=now, **body.model_dump()
        )

    def _load_contract(self, contract_id: UUID) -> Contract | None:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT contract_id, organization_id, title, contract_type, partner_status,
                           preliminary_only, valid_from, valid_to, approved_at, approved_by,
                           notes, created_at, updated_at
                    FROM federation_contracts WHERE contract_id=%s
                    """,
                    (str(contract_id),),
                )
                row = cur.fetchone()
                if not row:
                    return None
                cur.execute(
                    "SELECT spot_id FROM federation_contract_spots WHERE contract_id=%s",
                    (str(contract_id),),
                )
                spots = [UUID(str(r[0])) for r in cur.fetchall()]
                cur.execute(
                    "SELECT installation_id FROM federation_contract_installations WHERE contract_id=%s",
                    (str(contract_id),),
                )
                installations = [UUID(str(r[0])) for r in cur.fetchall()]
        return Contract(
            contract_id=UUID(str(row[0])),
            organization_id=UUID(str(row[1])),
            title=row[2],
            contract_type=row[3],
            partner_status=row[4],
            preliminary_only=row[5],
            valid_from=row[6],
            valid_to=row[7],
            approved_at=row[8],
            approved_by=row[9],
            notes=row[10],
            created_at=row[11],
            updated_at=row[12],
            spot_ids=spots,
            club_ids=[],
            installation_ids=installations,
            boat_ids=[],
            federation_calendar_event_ids=[],
        )

    @property
    def contracts(self) -> dict[UUID, Contract]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT contract_id FROM federation_contracts")
                ids = [UUID(str(r[0])) for r in cur.fetchall()]
        return {i: c for i in ids if (c := self._load_contract(i)) is not None}

    def change_contract_status(
        self,
        contract_id: UUID,
        *,
        new_status: str,
        reason: str,
        actor: str,
        approve: bool = False,
    ) -> Contract:
        c = self._load_contract(contract_id)
        if not c:
            raise KeyError("contract not found")
        assert_transition(c.partner_status, new_status)
        if new_status in {"CONTRACTED", "ACTIVE"} and c.preliminary_only:
            raise PartnerStatusError(
                "clear preliminary_only / replace with signed contract before CONTRACTED/ACTIVE"
            )
        if new_status in {"CONTRACTED", "ACTIVE"} and not approve:
            raise PartnerStatusError(f"{new_status} requires human approve=true")
        now = _utcnow()
        approved_at = now if approve and new_status in {"CONTRACTED", "ACTIVE"} else c.approved_at
        approved_by = actor if approve and new_status in {"CONTRACTED", "ACTIVE"} else c.approved_by
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE federation_contracts
                    SET partner_status=%s, updated_at=%s, approved_at=%s, approved_by=%s
                    WHERE contract_id=%s
                    """,
                    (new_status, now, approved_at, approved_by, str(contract_id)),
                )
                org = self._get_org(c.organization_id)
                if org and is_binding_contract(new_status) and can_bump_org(org.partner_status, new_status):
                    cur.execute(
                        """
                        UPDATE federation_organizations
                        SET partner_status=%s, updated_at=%s WHERE organization_id=%s
                        """,
                        (new_status, now, str(c.organization_id)),
                    )
            conn.commit()
        self._audit(
            "contract.status",
            contract_id=str(contract_id),
            from_status=c.partner_status,
            to_status=new_status,
            reason=reason,
            actor=actor,
            approve=approve,
        )
        out = self._load_contract(contract_id)
        assert out is not None
        return out

    def add_capacity(self, body: CapacityIn) -> CapacityPool:
        if self._load_contract(body.contract_id) is None:
            raise KeyError("contract not found")
        cap_id = uuid4()
        now = _utcnow()
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO federation_capacity_pools (
                      capacity_id, contract_id, unit, discipline_slugs, quantity_limit,
                      period, tariff_json, resource_label, created_at
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s)
                    """,
                    (
                        str(cap_id),
                        str(body.contract_id),
                        body.unit,
                        body.discipline_slugs,
                        body.quantity_limit,
                        body.period,
                        json.dumps(body.tariff) if body.tariff is not None else None,
                        body.resource_label,
                        now,
                    ),
                )
            conn.commit()
        self._audit("capacity.create", capacity_id=str(cap_id))
        return CapacityPool(capacity_id=cap_id, created_at=now, **body.model_dump())

    @property
    def capacities(self) -> dict[UUID, CapacityPool]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT capacity_id, contract_id, unit, discipline_slugs, quantity_limit,
                           period, tariff_json, resource_label, created_at
                    FROM federation_capacity_pools
                    """
                )
                rows = cur.fetchall()
        out: dict[UUID, CapacityPool] = {}
        for r in rows:
            cid = UUID(str(r[0]))
            out[cid] = CapacityPool(
                capacity_id=cid,
                contract_id=UUID(str(r[1])),
                unit=r[2],
                discipline_slugs=list(r[3] or []),
                quantity_limit=float(r[4]) if r[4] is not None else None,
                period=r[5],
                tariff=r[6] if isinstance(r[6], dict) else None,
                resource_label=r[7],
                created_at=r[8],
            )
        return out

    def add_usage(self, body: UsageIn) -> UsageLedgerEntry:
        if self._load_contract(body.contract_id) is None:
            raise KeyError("contract not found")
        if body.capacity_id and body.capacity_id not in self.capacities:
            raise KeyError("capacity not found")
        uid = uuid4()
        now = _utcnow()
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO federation_usage_ledger (
                      usage_id, contract_id, capacity_id, booked_qty, used_qty,
                      period_start, period_end, federation_event_id, evidence_note,
                      economy_exported, created_at
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,false,%s)
                    """,
                    (
                        str(uid),
                        str(body.contract_id),
                        str(body.capacity_id) if body.capacity_id else None,
                        body.booked_qty,
                        body.used_qty,
                        body.period_start,
                        body.period_end,
                        body.federation_event_id,
                        body.evidence_note,
                        now,
                    ),
                )
            conn.commit()
        self._audit("usage.create", usage_id=str(uid))
        return UsageLedgerEntry(
            usage_id=uid, created_at=now, economy_exported=False, **body.model_dump()
        )

    @property
    def usages(self) -> dict[UUID, UsageLedgerEntry]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT usage_id, contract_id, capacity_id, booked_qty, used_qty,
                           period_start, period_end, federation_event_id, evidence_note,
                           economy_exported, created_at
                    FROM federation_usage_ledger
                    """
                )
                rows = cur.fetchall()
        out: dict[UUID, UsageLedgerEntry] = {}
        for r in rows:
            uid = UUID(str(r[0]))
            out[uid] = UsageLedgerEntry(
                usage_id=uid,
                contract_id=UUID(str(r[1])),
                capacity_id=UUID(str(r[2])) if r[2] else None,
                booked_qty=float(r[3]) if r[3] is not None else None,
                used_qty=float(r[4]) if r[4] is not None else None,
                period_start=r[5],
                period_end=r[6],
                federation_event_id=r[7],
                evidence_note=r[8],
                economy_exported=bool(r[9]),
                created_at=r[10],
            )
        return out

    def export_usage_to_economy(self, usage_id: UUID) -> UsageLedgerEntry:
        u = self.usages.get(usage_id)
        if not u:
            raise KeyError("usage not found")
        c = self._load_contract(u.contract_id)
        if not c:
            raise KeyError("contract not found")
        if not allows_economy_export(c.partner_status, preliminary_only=c.preliminary_only):
            raise PartnerStatusError(
                "economy export only for CONTRACTED/ACTIVE non-preliminary contracts"
            )
        if u.used_qty is None:
            raise PartnerStatusError("cannot export usage with unknown used_qty (missing ≠ 0)")
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE federation_usage_ledger SET economy_exported=true WHERE usage_id=%s",
                    (str(usage_id),),
                )
            conn.commit()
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
        return self.usages[usage_id]

    def add_safety_doc(self, body: SafetyDocIn) -> SafetyDoc:
        sid = uuid4()
        now = _utcnow()
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO federation_safety_docs (
                      safety_doc_id, contract_id, spot_id, installation_id,
                      document_kind, valid_to, verification_status, label, created_at
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (
                        str(sid),
                        str(body.contract_id) if body.contract_id else None,
                        str(body.spot_id) if body.spot_id else None,
                        str(body.installation_id) if body.installation_id else None,
                        body.document_kind,
                        body.valid_to,
                        body.verification_status,
                        body.label,
                        now,
                    ),
                )
            conn.commit()
        self._audit("safety.create", safety_doc_id=str(sid))
        return SafetyDoc(safety_doc_id=sid, created_at=now, **body.model_dump())

    @property
    def safety_docs(self) -> dict[UUID, SafetyDoc]:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT safety_doc_id, contract_id, spot_id, installation_id,
                           document_kind, valid_to, verification_status, label, created_at
                    FROM federation_safety_docs
                    """
                )
                rows = cur.fetchall()
        out: dict[UUID, SafetyDoc] = {}
        for r in rows:
            sid = UUID(str(r[0]))
            out[sid] = SafetyDoc(
                safety_doc_id=sid,
                contract_id=UUID(str(r[1])) if r[1] else None,
                spot_id=UUID(str(r[2])) if r[2] else None,
                installation_id=UUID(str(r[3])) if r[3] else None,
                document_kind=r[4],
                valid_to=r[5],
                verification_status=r[6],
                label=r[7],
                created_at=r[8],
            )
        return out

    def list_expiring(self, *, within_days: int = 60, today: date | None = None) -> list[ExpiryItem]:
        today = today or date.today()
        out: list[ExpiryItem] = []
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

    def load_pilot_fixtures(self, path: Path | None = None) -> dict[str, Any]:
        path = path or _FIXTURES
        if not path.is_file():
            return {"loaded": 0, "path": str(path), "ok": False}
        # idempotent: skip if any pilot note exists
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT COUNT(*) FROM federation_contracts WHERE notes ILIKE %s",
                    ("%pilot_fixture_v0%",),
                )
                if cur.fetchone()[0] > 0:
                    return {"loaded": 0, "skipped": True, "ok": True}
        raw = json.loads(path.read_text(encoding="utf-8"))
        # Use memory-less path via create_* methods
        from .models import OrganizationIn as OIn, ContractIn as CIn, CapacityIn as CapIn, SafetyDocIn as SIn

        loaded = 0
        for item in raw.get("pilots", []):
            org = self.create_organization(OIn(**item["organization"]))
            contract_body = dict(item["contract"])
            contract_body["organization_id"] = org.organization_id
            for key in ("spot_ids", "club_ids", "installation_ids", "boat_ids"):
                contract_body[key] = _as_uuid_list(contract_body.get(key, []))
            contract_body["notes"] = (
                (contract_body.get("notes") or "") + " | pilot_fixture_v0"
            ).strip(" |")
            if isinstance(contract_body.get("valid_from"), str):
                contract_body["valid_from"] = date.fromisoformat(contract_body["valid_from"])
            if contract_body.get("valid_to"):
                contract_body["valid_to"] = date.fromisoformat(contract_body["valid_to"])
            # calendar ids kept in notes for PG v0 (column not yet in DDL)
            cal = contract_body.pop("federation_calendar_event_ids", [])
            if cal:
                contract_body["notes"] = (
                    (contract_body.get("notes") or "") + f" | calendar:{','.join(cal)}"
                )
            contract = self.create_contract(CIn(**contract_body))
            for cap in item.get("capacities", []):
                self.add_capacity(CapIn(contract_id=contract.contract_id, **cap))
            for safety in item.get("safety_docs", []):
                payload = dict(safety)
                if payload.get("spot_id"):
                    payload["spot_id"] = UUID(payload["spot_id"])
                if payload.get("installation_id"):
                    payload["installation_id"] = UUID(payload["installation_id"])
                payload["contract_id"] = contract.contract_id
                self.add_safety_doc(SIn(**payload))
            loaded += 1
        return {"loaded": loaded, "path": str(path), "ok": True, "synthetic": True, "storage": "postgres"}
