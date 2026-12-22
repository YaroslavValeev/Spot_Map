"""HTTP API for event↔spot proposals. Approve never invents L2 without human gate."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query

from ..config import settings
from .models import EventSpotDecideIn, EventSpotProposalIn
from .store import EventProposalError, get_store

router = APIRouter(prefix="/v1/proposals", tags=["event-spot-proposals"])
public_router = APIRouter(prefix="/v1/public", tags=["event-spot-links-public"])


def _require_token(token: str | None) -> None:
    expected = (settings.moderation_token or "").strip()
    if not expected:
        if (settings.app_env or "").lower() in {"production", "prod"}:
            raise HTTPException(403, detail="proposal writes disabled without MODERATION_TOKEN")
        return
    if not token or token.strip() != expected:
        raise HTTPException(401, detail="invalid moderation token")


def _dump(p) -> dict:
    d = p.model_dump(mode="json")
    d["l2_signal_allowed"] = p.l2_signal_allowed
    d["rules"] = {
        "map_presence_is_not_l2": True,
        "pending_is_not_approved": True,
        "deep_link_requires_approve": True,
    }
    return d


@router.get("/health")
def proposals_health() -> dict:
    from .pg_store import PgEventProposalStore

    store = get_store()
    rows = store.list()
    return {
        "ok": True,
        "storage": "postgres" if isinstance(store, PgEventProposalStore) else "memory",
        "counts": {
            "proposals": len(rows),
            "pending": sum(1 for r in rows if r.status == "pending"),
            "approved": sum(1 for r in rows if r.status == "approved"),
        },
        "note": "approved proposals allow L2 calendar signal; pending do not",
    }


@router.get("")
def list_proposals(
    status: str | None = Query(default=None),
    event_code: str | None = Query(default=None),
    spot_id: UUID | None = Query(default=None),
) -> list[dict]:
    return [
        _dump(p)
        for p in get_store().list(status=status, event_code=event_code, spot_id=spot_id)
    ]


@router.get("/{proposal_id}")
def get_proposal(proposal_id: UUID) -> dict:
    try:
        return _dump(get_store().get(proposal_id))
    except KeyError as exc:
        raise HTTPException(404, detail=str(exc)) from exc


@router.post("")
def create_proposal(
    body: EventSpotProposalIn,
    x_moderation_token: str | None = Header(default=None),
) -> dict:
    _require_token(x_moderation_token)
    try:
        p = get_store().create(body)
    except EventProposalError as exc:
        raise HTTPException(400, detail=str(exc)) from exc
    return _dump(p)


def public_link_payload(p) -> dict:
    """Calendar-safe approved link. Pending proposals are never included here."""
    return {
        "proposal_id": str(p.proposal_id),
        "event_code": p.event_code,
        "event_start": p.event_start.isoformat() if p.event_start else None,
        "event_end": p.event_end.isoformat() if p.event_end else None,
        "spot_id": str(p.spot_id),
        "public_label": p.public_label,
        "approved_at": p.approved_at.isoformat() if p.approved_at else None,
        "l2_signal_allowed": True,
        "spot_card_path": f"/v1/public/places/{p.spot_id}?entity_type=spot",
        "map_url": "https://map.mywavewake.ru/",
    }


@public_router.get("/event-spot-links")
def public_event_spot_links(
    event_code: str | None = Query(default=None),
    spot_id: UUID | None = Query(default=None),
) -> dict:
    """Read-only approved event↔spot links for calendar consumers. Pending is hidden."""
    rows = get_store().list(status="approved", event_code=event_code, spot_id=spot_id)
    links = [public_link_payload(p) for p in rows if p.l2_signal_allowed]
    return {
        "ok": True,
        "l2_signal": "SpotMap L2 linked" if links else None,
        "count": len(links),
        "links": links,
        "rules": {
            "pending_is_hidden": True,
            "map_presence_is_not_l2": True,
            "deep_link_owned_by_calendar": True,
        },
    }


@router.post("/{proposal_id}/decide")
def decide_proposal(
    proposal_id: UUID,
    body: EventSpotDecideIn,
    x_moderation_token: str | None = Header(default=None),
) -> dict:
    """Human gate: approved requires approve=true. Does not touch calendar deep-links."""
    _require_token(x_moderation_token)
    try:
        p = get_store().decide(proposal_id, body)
    except KeyError as exc:
        raise HTTPException(404, detail=str(exc)) from exc
    except EventProposalError as exc:
        raise HTTPException(400, detail=str(exc)) from exc
    return _dump(p)
