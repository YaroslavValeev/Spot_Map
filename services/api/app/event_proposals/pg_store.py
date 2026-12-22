"""Postgres-backed event↔spot proposals (migration 006)."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from ..db import get_connection
from .models import EventSpotDecideIn, EventSpotProposal, EventSpotProposalIn
from .store import EventProposalError, EventProposalStore

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "event_proposals_m02_v0.json"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _row_to_proposal(row: tuple) -> EventSpotProposal:
    return EventSpotProposal(
        proposal_id=row[0],
        proposal_kind=row[1],
        event_code=row[2],
        event_start=row[3],
        event_end=row[4],
        spot_id=row[5],
        public_label=row[6],
        requested_action=row[7],
        deep_link_policy=row[8],
        notes=row[9],
        status=row[10],
        approved_at=row[11],
        approved_by=row[12],
        created_at=row[13],
        updated_at=row[14],
    )


_SELECT = """
SELECT proposal_id, proposal_kind, event_code, event_start, event_end, spot_id,
       public_label, requested_action, deep_link_policy, notes, status,
       approved_at, approved_by, created_at, updated_at
FROM spotmap_event_spot_proposals
"""


class PgEventProposalStore(EventProposalStore):
    """Same interface as memory store; persists to spotmap_event_spot_proposals."""

    def __init__(self) -> None:
        super().__init__()
        # Keep audit in memory; proposals live in DB.
        self.proposals = {}  # unused for reads; interface compat

    def create(self, body: EventSpotProposalIn) -> EventSpotProposal:
        pid = uuid4()
        now = _utcnow()
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT proposal_id FROM spotmap_event_spot_proposals
                    WHERE event_code=%s AND spot_id=%s
                    """,
                    (body.event_code, str(body.spot_id)),
                )
                if cur.fetchone():
                    raise EventProposalError(
                        f"proposal already exists for {body.event_code} + spot"
                    )
                cur.execute(
                    """
                    INSERT INTO spotmap_event_spot_proposals (
                      proposal_id, proposal_kind, event_code, event_start, event_end,
                      spot_id, public_label, requested_action, deep_link_policy,
                      notes, status, created_at, updated_at
                    ) VALUES (
                      %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'pending',%s,%s
                    )
                    """,
                    (
                        str(pid),
                        body.proposal_kind,
                        body.event_code,
                        body.event_start,
                        body.event_end,
                        str(body.spot_id),
                        body.public_label,
                        body.requested_action,
                        body.deep_link_policy,
                        body.notes,
                        now,
                        now,
                    ),
                )
            conn.commit()
        self._audit(
            "proposal.create",
            proposal_id=str(pid),
            event_code=body.event_code,
            status="pending",
        )
        return self.get(pid)

    def list(
        self,
        *,
        status: str | None = None,
        event_code: str | None = None,
        spot_id: UUID | None = None,
    ) -> list[EventSpotProposal]:
        clauses: list[str] = []
        args: list = []
        if status:
            clauses.append("status=%s")
            args.append(status)
        if event_code:
            clauses.append("event_code=%s")
            args.append(event_code)
        if spot_id:
            clauses.append("spot_id=%s")
            args.append(str(spot_id))
        sql = _SELECT
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY created_at DESC"
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, args)
                rows = cur.fetchall()
        return [_row_to_proposal(r) for r in rows]

    def get(self, proposal_id: UUID) -> EventSpotProposal:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(_SELECT + " WHERE proposal_id=%s", (str(proposal_id),))
                row = cur.fetchone()
        if not row:
            raise KeyError("proposal not found")
        return _row_to_proposal(row)

    def decide(self, proposal_id: UUID, body: EventSpotDecideIn) -> EventSpotProposal:
        if body.decision == "approved" and not body.approve:
            raise EventProposalError("approve=true required for approved decision")
        p = self.get(proposal_id)
        if p.status != "pending":
            raise EventProposalError(f"proposal already {p.status}")
        now = _utcnow()
        notes = p.notes or ""
        if body.reason:
            notes = f"{notes} | decide:{body.reason}".strip(" |")
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE spotmap_event_spot_proposals
                    SET status=%s, updated_at=%s, approved_at=%s, approved_by=%s, notes=%s
                    WHERE proposal_id=%s
                    """,
                    (
                        body.decision,
                        now,
                        now if body.decision == "approved" else None,
                        body.actor if body.decision == "approved" else None,
                        notes,
                        str(proposal_id),
                    ),
                )
            conn.commit()
        updated = self.get(proposal_id)
        self._audit(
            "proposal.decide",
            proposal_id=str(proposal_id),
            decision=body.decision,
            actor=body.actor,
            l2_signal_allowed=updated.l2_signal_allowed,
        )
        return updated

    def load_m02_fixture(self, path: Path | None = None) -> dict:
        path = path or _FIXTURES
        if not path.is_file():
            return {"loaded": 0, "path": str(path), "ok": False}
        raw = json.loads(path.read_text(encoding="utf-8"))
        loaded = 0
        for item in raw.get("proposals", []):
            body = dict(item)
            body["spot_id"] = UUID(body["spot_id"])
            if isinstance(body.get("event_start"), str):
                body["event_start"] = date.fromisoformat(body["event_start"])
            if isinstance(body.get("event_end"), str):
                body["event_end"] = date.fromisoformat(body["event_end"])
            mark = raw.get("fixture_mark", "event_proposal_fixture_v0")
            body["notes"] = ((body.get("notes") or "") + f" | {mark}").strip(" |")
            try:
                self.create(EventSpotProposalIn(**body))
                loaded += 1
            except EventProposalError:
                continue
            except Exception:
                # Table may not exist yet during local boot before migration.
                return {"loaded": loaded, "ok": False, "path": str(path), "error": "db"}
        return {"loaded": loaded, "ok": True, "path": str(path)}
