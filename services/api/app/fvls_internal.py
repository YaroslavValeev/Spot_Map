"""Minimal federation-only place proposals, independent of public passports."""
from __future__ import annotations

import hmac
import re
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from psycopg.types.json import Jsonb

from .config import settings
from .db import get_connection
from .disciplines import SPORT_SLUGS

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
    confirmation_reference: str | None = Field(
        default=None, min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$"
    )


def _authorize_scoped(authorization: str | None, event_id: UUID, token: str, event_ids: str) -> None:
    credentials = [value for value in (settings.fvls_integration_token, settings.fvls_feed_token,
                                       settings.fvls_confirmation_token) if value]
    if len(set(credentials)) != len(credentials):
        raise HTTPException(403, "Federation credentials must be distinct")
    allowed = {value.strip() for value in event_ids.split(",") if value.strip()}
    if not token or not allowed:
        raise HTTPException(403, "Integration scope disabled")
    prefix = "Bearer "
    if not authorization or not authorization.startswith(prefix) or not hmac.compare_digest(
        authorization[len(prefix):].encode("utf-8"), token.encode("utf-8")
    ):
        raise HTTPException(401, "Invalid integration credential")
    if str(event_id) not in allowed:
        raise HTTPException(403, "Event is outside integration scope")


def _authorize_feed(authorization: str | None, event_id: UUID) -> None:
    expected = settings.fvls_feed_token
    if expected and any(
        other and hmac.compare_digest(expected.encode("utf-8"), other.encode("utf-8"))
        for other in (settings.fvls_integration_token, settings.fvls_confirmation_token)
    ):
        raise HTTPException(403, "Federation feed disabled")
    _authorize_scoped(authorization, event_id, expected, settings.fvls_feed_event_ids)


@router.get("/events/{event_id}/place/changes")
def place_changes(
    event_id: UUID,
    after_revision: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    authorization: str | None = Header(default=None),
):
    """Read an event-scoped feed without consuming or modifying the outbox."""
    _authorize_feed(authorization, event_id)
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


@router.get("/events/{event_id}/place/revisions/{revision}")
def place_revision(event_id: UUID, revision: int, authorization: str | None = Header(default=None)):
    """Read the exact immutable revision with the separately scoped feed credential."""
    _authorize_feed(authorization, event_id)
    if revision < 1:
        raise HTTPException(422, "Invalid revision")
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT snapshot FROM fvls_place_proposal_history WHERE event_id=%s AND revision=%s",
            (event_id, revision),
        )
        row = cur.fetchone()
    if row is None:
        raise HTTPException(404, "Place revision not found")
    return row[0]


@router.get("/events/{event_id}/place")
def get_place(event_id: UUID, authorization: str | None = Header(default=None)):
    _authorize_scoped(authorization, event_id, settings.fvls_integration_token, settings.fvls_write_event_ids)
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
    _authorize_scoped(authorization, event_id, settings.fvls_integration_token, settings.fvls_write_event_ids)
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT snapshot FROM fvls_place_proposal_history "
                    "WHERE event_id=%s ORDER BY revision", (event_id,))
        rows = cur.fetchall()
    return [row[0] for row in rows]


@router.put("/events/{event_id}/place")
def put_place(event_id: UUID, body: PlaceProposal, authorization: str | None = Header(default=None)):
    if body.usage_status == "confirmed":
        confirmation = settings.fvls_confirmation_token
        if not confirmation or any(
            other and hmac.compare_digest(confirmation.encode("utf-8"), other.encode("utf-8"))
            for other in (settings.fvls_integration_token, settings.fvls_feed_token)
        ):
            raise HTTPException(403, "Confirmation credential disabled")
        _authorize_scoped(authorization, event_id, confirmation, settings.fvls_confirmation_event_ids)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", settings.fvls_confirmation_actor_id):
            raise HTTPException(403, "Confirmation actor not configured")
        if body.verification_status != "verified" or not body.confirmation_reference or not body.disciplines:
            raise HTTPException(422, "Verified place, disciplines and confirmation reference required")
    else:
        _authorize_scoped(
            authorization, event_id, settings.fvls_integration_token, settings.fvls_write_event_ids
        )
        if body.confirmation_reference is not None:
            raise HTTPException(422, "Confirmation reference applies only to confirmed usage")
    if body.club_id is not None:
        raise HTTPException(422, "Club-to-spot relationship is not verifiable")
    snapshot = body.model_dump(mode="json")
    if body.confirmation_reference is None:
        snapshot.pop("confirmation_reference")
    else:
        snapshot["confirmed_by"] = settings.fvls_confirmation_actor_id
    snapshot["event_id"] = str(event_id)
    if len(set(body.disciplines)) != len(body.disciplines) or any(code not in SPORT_SLUGS for code in body.disciplines):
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
            if body.usage_status == "confirmed" and previous and previous[1]["usage_status"] not in {"negotiating", "confirmed"}:
                raise HTTPException(409, "Place usage must be negotiating before confirmation")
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
