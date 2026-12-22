"""Draft HTTP API for Federation Partnership Registry (in-memory)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field

from ..config import settings
from .models import (
    CapacityIn,
    ContractIn,
    OrganizationIn,
    SafetyDocIn,
    StatusChangeIn,
    UsageIn,
)
from .status import PARTNER_STATUSES, PartnerStatusError
from .store import get_store

router = APIRouter(prefix="/v1/partners", tags=["partnership-registry"])


def _require_token(token: str | None) -> None:
    expected = (settings.moderation_token or "").strip()
    if not expected:
        # In development allow writes without token when empty — still not prod DB.
        if (settings.app_env or "").lower() in {"production", "prod"}:
            raise HTTPException(403, detail="partnership writes disabled without MODERATION_TOKEN")
        return
    if not token or token.strip() != expected:
        raise HTTPException(401, detail="invalid moderation token")


@router.get("/health")
def partners_health() -> dict:
    from ..config import settings
    from .pg_store import PgPartnershipStore

    store = get_store()
    storage = "postgres" if isinstance(store, PgPartnershipStore) else "memory"
    return {
        "ok": True,
        "storage": storage,
        "partnership_use_postgres": bool(settings.partnership_use_postgres),
        "map_tables_untouched": True,
        "statuses": list(PARTNER_STATUSES),
        "counts": {
            "organizations": len(store.organizations),
            "contracts": len(store.contracts),
            "capacities": len(store.capacities),
            "usages": len(store.usages),
            "safety_docs": len(store.safety_docs),
        },
        "canon": "ADR-007",
        "rules": {
            "map_presence_is_not_contract": True,
            "preliminary_is_not_contracted": True,
            "missing_usage_is_not_zero": True,
        },
    }


@router.get("/statuses")
def list_statuses() -> dict:
    return {"statuses": list(PARTNER_STATUSES)}


@router.get("/organizations")
def list_organizations(
    status: str | None = Query(default=None),
) -> list[dict]:
    store = get_store()
    rows = list(store.organizations.values())
    if status:
        rows = [o for o in rows if o.partner_status == status]
    return [o.model_dump(mode="json") for o in rows]


@router.post("/organizations")
def create_organization(
    body: OrganizationIn,
    x_moderation_token: str | None = Header(default=None),
) -> dict:
    _require_token(x_moderation_token)
    org = get_store().create_organization(body)
    return org.model_dump(mode="json")


@router.get("/contracts")
def list_contracts(
    status: str | None = Query(default=None),
    spot_id: UUID | None = Query(default=None),
    organization_id: UUID | None = Query(default=None),
) -> list[dict]:
    store = get_store()
    rows = list(store.contracts.values())
    if status:
        rows = [c for c in rows if c.partner_status == status]
    if organization_id:
        rows = [c for c in rows if c.organization_id == organization_id]
    if spot_id:
        rows = [c for c in rows if spot_id in c.spot_ids]
    out = []
    for c in rows:
        d = c.model_dump(mode="json")
        d["is_binding"] = c.is_binding
        d["economy_export_allowed"] = c.economy_export_allowed
        out.append(d)
    return out


STATUS_LABEL_RU = {
    "DISCOVERED": "Обнаружено",
    "CONTACTED": "Контакт",
    "NEGOTIATION": "Переговоры",
    "PRELIMINARY": "Предварительно (≠ договор)",
    "CONTRACTED": "Договор",
    "ACTIVE": "Активный договор",
    "SUSPENDED": "Приостановлен",
    "TERMINATED": "Завершён",
}


@router.get("/by-entity")
def partner_status_by_entity(
    spot_id: UUID | None = Query(default=None),
    installation_id: UUID | None = Query(default=None),
) -> dict:
    """Read-only overlay for map card. Does not change pin_kind."""
    if not spot_id and not installation_id:
        raise HTTPException(400, detail="spot_id or installation_id required")
    store = get_store()
    rows = list(store.contracts.values())
    matched = []
    for c in rows:
        if spot_id and spot_id in c.spot_ids:
            matched.append(c)
        elif installation_id and installation_id in c.installation_ids:
            matched.append(c)
    items = []
    for c in matched:
        items.append(
            {
                "contract_id": str(c.contract_id),
                "title": c.title,
                "partner_status": c.partner_status,
                "partner_status_label_ru": STATUS_LABEL_RU.get(
                    c.partner_status, c.partner_status
                ),
                "preliminary_only": c.preliminary_only,
                "is_binding": c.is_binding,
            }
        )
    return {
        "spot_id": str(spot_id) if spot_id else None,
        "installation_id": str(installation_id) if installation_id else None,
        "map_presence_is_not_contract": True,
        "pin_kind_unchanged": True,
        "contracts": items,
    }


@router.post("/contracts")
def create_contract(
    body: ContractIn,
    x_moderation_token: str | None = Header(default=None),
) -> dict:
    _require_token(x_moderation_token)
    try:
        c = get_store().create_contract(body)
    except KeyError as exc:
        raise HTTPException(404, detail=str(exc)) from exc
    except PartnerStatusError as exc:
        raise HTTPException(400, detail=str(exc)) from exc
    d = c.model_dump(mode="json")
    d["is_binding"] = c.is_binding
    return d


@router.post("/contracts/{contract_id}/status")
def change_status(
    contract_id: UUID,
    body: StatusChangeIn,
    x_moderation_token: str | None = Header(default=None),
) -> dict:
    """Human-gated status change. CONTRACTED/ACTIVE require approve=true."""
    _require_token(x_moderation_token)
    try:
        c = get_store().change_contract_status(
            contract_id,
            new_status=body.new_status,
            reason=body.reason,
            actor=body.actor,
            approve=body.approve,
        )
    except KeyError as exc:
        raise HTTPException(404, detail=str(exc)) from exc
    except PartnerStatusError as exc:
        raise HTTPException(400, detail=str(exc)) from exc
    d = c.model_dump(mode="json")
    d["is_binding"] = c.is_binding
    d["economy_export_allowed"] = c.economy_export_allowed
    return d


@router.post("/contracts/{contract_id}/capacity")
def add_capacity(
    contract_id: UUID,
    body: CapacityIn,
    x_moderation_token: str | None = Header(default=None),
) -> dict:
    _require_token(x_moderation_token)
    if body.contract_id != contract_id:
        raise HTTPException(400, detail="contract_id mismatch")
    try:
        cap = get_store().add_capacity(body)
    except KeyError as exc:
        raise HTTPException(404, detail=str(exc)) from exc
    return cap.model_dump(mode="json")


@router.post("/usage")
def add_usage(
    body: UsageIn,
    x_moderation_token: str | None = Header(default=None),
) -> dict:
    _require_token(x_moderation_token)
    try:
        u = get_store().add_usage(body)
    except KeyError as exc:
        raise HTTPException(404, detail=str(exc)) from exc
    return u.model_dump(mode="json")


@router.post("/usage/{usage_id}/export-economy")
def export_economy(
    usage_id: UUID,
    x_moderation_token: str | None = Header(default=None),
) -> dict:
    _require_token(x_moderation_token)
    try:
        u = get_store().export_usage_to_economy(usage_id)
    except KeyError as exc:
        raise HTTPException(404, detail=str(exc)) from exc
    except PartnerStatusError as exc:
        raise HTTPException(400, detail=str(exc)) from exc
    return u.model_dump(mode="json")


@router.post("/safety-docs")
def add_safety(
    body: SafetyDocIn,
    x_moderation_token: str | None = Header(default=None),
) -> dict:
    _require_token(x_moderation_token)
    doc = get_store().add_safety_doc(body)
    return doc.model_dump(mode="json")


@router.get("/contracts/expiring")
def expiring(
    within_days: int = Query(default=60, ge=1, le=366),
) -> list[dict]:
    items = get_store().list_expiring(within_days=within_days)
    return [i.model_dump(mode="json") for i in items]


@router.get("/audit")
def audit_tail(limit: int = Query(default=50, ge=1, le=500)) -> list[dict]:
    return get_store().audit[-limit:]


class PilotReloadBody(BaseModel):
    confirm: str = Field(..., description="Must be RELOAD_PILOTS")


@router.post("/fixtures/reload-pilots")
def reload_pilots(
    body: PilotReloadBody,
    x_moderation_token: str | None = Header(default=None),
) -> dict:
    _require_token(x_moderation_token)
    if body.confirm != "RELOAD_PILOTS":
        raise HTTPException(400, detail="confirm must be RELOAD_PILOTS")
    from .store import reset_store_for_tests

    store = reset_store_for_tests()
    return store.load_pilot_fixtures()
