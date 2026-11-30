"""Minimal federation-only place proposals, independent of public passports."""
from __future__ import annotations

import hmac
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from psycopg.types.json import Jsonb

from .config import settings
from .db import get_connection

router = APIRouter(prefix="/v1/internal/fvls", tags=["federation integration"])
UsageStatus = Literal["proposed", "reviewing", "negotiating", "confirmed", "rejected", "replaced"]
VerificationStatus = Literal["unverified", "reviewing", "verified", "disputed"]
TRANSITIONS = {
    "proposed": {"proposed", "reviewing", "negotiating", "rejected", "replaced"},
    "reviewing": {"reviewing", "negotiating", "confirmed", "rejected", "replaced"},
    "negotiating": {"negotiating", "reviewing", "confirmed", "rejected", "replaced"},
    "confirmed": {"confirmed", "reviewing", "replaced"},
    "rejected": {"rejected", "reviewing", "replaced"},
    "replaced": {"replaced", "proposed"},
}


class PlaceProposal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    spot_id: UUID
    club_id: UUID | None = None
    installation_id: UUID | None = None
    disciplines: list[str] = Field(default_factory=list, max_length=30)
    verification_status: VerificationStatus
    usage_status: UsageStatus
    revision: int = Field(ge=1)


def _authorize(authorization: str | None) -> None:
    expected = settings.fvls_integration_token
    if not expected:
        raise HTTPException(403, "Federation integration disabled")
    prefix = "Bearer "
    if not authorization or not authorization.startswith(prefix):
        raise HTTPException(401, "Invalid integration credential")
    supplied = authorization[len(prefix):]
    if not hmac.compare_digest(supplied.encode("utf-8"), expected.encode("utf-8")):
        raise HTTPException(401, "Invalid integration credential")


@router.get("/events/{event_id}/place/changes")
def place_changes(
    event_id: UUID,
    after_revision: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    authorization: str | None = Header(default=None),
):
    """Read an event-scoped feed without consuming or modifying the outbox."""
    expected = settings.fvls_feed_token
    allowed = {value.strip() for value in settings.fvls_feed_event_ids.split(",") if value.strip()}
    if not expected or not allowed or (
        settings.fvls_integration_token
        and hmac.compare_digest(expected.encode("utf-8"), settings.fvls_integration_token.encode("utf-8"))
    ):
        raise HTTPException(403, "Federation feed disabled")
    prefix = "Bearer "
    if not authorization or not authorization.startswith(prefix) or not hmac.compare_digest(
        authorization[len(prefix):].encode("utf-8"), expected.encode("utf-8")
    ):
        raise HTTPException(401, "Invalid feed credential")
    if str(event_id) not in allowed:
        raise HTTPException(403, "Event is outside feed scope")
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT revision, topic, payload FROM fvls_place_outbox "
            "WHERE event_id=%s AND revision>%s ORDER BY revision LIMIT %s",
            (event_id, after_revision, limit),
        )
        rows = cur.fetchall()
    return {
        "event_id": str(event_id),
        "items": [{"revision": row[0], "topic": row[1], "payload": row[2]} for row in rows],
    }


@router.get("/events/{event_id}/place")
def get_place(event_id: UUID, authorization: str | None = Header(default=None)):
    _authorize(authorization)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT snapshot FROM fvls_place_proposal_history "
            "WHERE event_id=%s ORDER BY revision DESC LIMIT 1", (event_id,)
        )
        row = cur.fetchone()
    if row is None:
        raise HTTPException(404, "Place proposal not found")
    return row[0]


@router.get("/events/{event_id}/place/history")
def place_history(event_id: UUID, authorization: str | None = Header(default=None)):
    _authorize(authorization)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT snapshot FROM fvls_place_proposal_history "
                    "WHERE event_id=%s ORDER BY revision", (event_id,))
        rows = cur.fetchall()
    return [row[0] for row in rows]


@router.put("/events/{event_id}/place")
def put_place(event_id: UUID, body: PlaceProposal, authorization: str | None = Header(default=None)):
    _authorize(authorization)
    snapshot = body.model_dump(mode="json")
    snapshot["event_id"] = str(event_id)
    if len(set(body.disciplines)) != len(body.disciplines) or any(
        not code or len(code) > 80 for code in body.disciplines
    ):
        raise HTTPException(422, "Invalid discipline list")
    with get_connection() as conn:
        with conn.transaction(), conn.cursor() as cur:
            # Lock per event also serializes initial creation.
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (str(event_id),))
            cur.execute("SELECT revision, snapshot FROM fvls_place_proposal_history "
                        "WHERE event_id=%s ORDER BY revision DESC LIMIT 1", (event_id,))
            previous = cur.fetchone()
            if previous and body.revision == previous[0]:
                if previous[1] == snapshot:
                    return previous[1]
                raise HTTPException(409, "Conflicting payload for revision")
            expected = previous[0] + 1 if previous else 1
            if body.revision != expected:
                raise HTTPException(409, "Unexpected revision")
            if not previous and body.usage_status != "proposed":
                raise HTTPException(409, "First revision must be proposed")
            if previous and body.usage_status not in TRANSITIONS[previous[1]["usage_status"]]:
                raise HTTPException(409, "Invalid place lifecycle transition")
            cur.execute("SELECT 1 FROM spots WHERE id=%s", (body.spot_id,))
            if cur.fetchone() is None:
                raise HTTPException(404, "Spot not found")
            if body.installation_id:
                cur.execute("SELECT 1 FROM cable_installations WHERE id=%s AND spot_id=%s",
                            (body.installation_id, body.spot_id))
                if cur.fetchone() is None:
                    raise HTTPException(409, "Installation does not belong to spot")
            if previous and previous[1]["spot_id"] != str(body.spot_id) and previous[1]["usage_status"] != "replaced":
                raise HTTPException(409, "Mark previous proposal replaced before changing spot")
            cur.execute(
                """INSERT INTO fvls_place_proposals
                (event_id,spot_id,club_id,installation_id,disciplines,verification_status,usage_status,revision)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (event_id) DO UPDATE SET spot_id=EXCLUDED.spot_id,
                club_id=EXCLUDED.club_id, installation_id=EXCLUDED.installation_id,
                disciplines=EXCLUDED.disciplines, verification_status=EXCLUDED.verification_status,
                usage_status=EXCLUDED.usage_status, revision=EXCLUDED.revision, updated_at=now()""",
                (event_id, body.spot_id, body.club_id, body.installation_id, Jsonb(body.disciplines),
                 body.verification_status, body.usage_status, body.revision),
            )
            cur.execute("INSERT INTO fvls_place_proposal_history(event_id,revision,snapshot) VALUES (%s,%s,%s)",
                        (event_id, body.revision, Jsonb(snapshot)))
            cur.execute("INSERT INTO fvls_place_outbox(event_id,revision,topic,payload) VALUES (%s,%s,%s,%s)",
                        (event_id, body.revision, "spotmap.event.place.changed.v1",
                         Jsonb({"event_id": str(event_id), "revision": body.revision,
                                "requires_review": ["calendar", "champ", "economics"]})))
    return snapshot
