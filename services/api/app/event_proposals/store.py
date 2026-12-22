"""In-memory event↔spot proposal store + fixture seed (M02 pending)."""

from __future__ import annotations

import json
import threading
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4

from ..config import settings
from .models import EventSpotDecideIn, EventSpotProposal, EventSpotProposalIn

_FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "event_proposals_m02_v0.json"

_store: EventProposalStore | None = None
_lock_global = threading.Lock()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EventProposalError(ValueError):
    pass


class EventProposalStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.proposals: dict[UUID, EventSpotProposal] = {}
        self.audit: list[dict] = []

    def _audit(self, action: str, **kwargs) -> None:
        self.audit.append({"action": action, "at": _utcnow().isoformat(), **kwargs})

    def create(self, body: EventSpotProposalIn) -> EventSpotProposal:
        with self._lock:
            for p in self.proposals.values():
                if p.event_code == body.event_code and p.spot_id == body.spot_id:
                    raise EventProposalError(
                        f"proposal already exists for {body.event_code} + spot"
                    )
            pid = uuid4()
            now = _utcnow()
            row = EventSpotProposal(
                proposal_id=pid,
                status="pending",
                approved_at=None,
                approved_by=None,
                created_at=now,
                updated_at=now,
                **body.model_dump(),
            )
            self.proposals[pid] = row
            self._audit(
                "proposal.create",
                proposal_id=str(pid),
                event_code=body.event_code,
                status="pending",
            )
            return row

    def list(
        self,
        *,
        status: str | None = None,
        event_code: str | None = None,
        spot_id: UUID | None = None,
    ) -> list[EventSpotProposal]:
        with self._lock:
            rows = list(self.proposals.values())
        if status:
            rows = [r for r in rows if r.status == status]
        if event_code:
            rows = [r for r in rows if r.event_code == event_code]
        if spot_id:
            rows = [r for r in rows if r.spot_id == spot_id]
        return sorted(rows, key=lambda r: r.created_at, reverse=True)

    def get(self, proposal_id: UUID) -> EventSpotProposal:
        with self._lock:
            p = self.proposals.get(proposal_id)
            if not p:
                raise KeyError("proposal not found")
            return p

    def decide(self, proposal_id: UUID, body: EventSpotDecideIn) -> EventSpotProposal:
        if body.decision == "approved" and not body.approve:
            raise EventProposalError("approve=true required for approved decision")
        with self._lock:
            p = self.proposals.get(proposal_id)
            if not p:
                raise KeyError("proposal not found")
            if p.status != "pending":
                raise EventProposalError(f"proposal already {p.status}")
            now = _utcnow()
            data = p.model_dump()
            data["status"] = body.decision
            data["updated_at"] = now
            if body.decision == "approved":
                data["approved_at"] = now
                data["approved_by"] = body.actor
            if body.reason:
                note = (data.get("notes") or "").strip()
                data["notes"] = f"{note} | decide:{body.reason}".strip(" |")
            updated = EventSpotProposal(**data)
            self.proposals[proposal_id] = updated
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
        return {"loaded": loaded, "ok": True, "path": str(path)}


def get_store() -> EventProposalStore:
    global _store
    with _lock_global:
        if _store is None:
            if settings.partnership_use_postgres:
                from .pg_store import PgEventProposalStore

                _store = PgEventProposalStore()
            else:
                _store = EventProposalStore()
            _store.load_m02_fixture()
        return _store


def reset_store_for_tests() -> EventProposalStore:
    global _store
    with _lock_global:
        _store = EventProposalStore()
        return _store
