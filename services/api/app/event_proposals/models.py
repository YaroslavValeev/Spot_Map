"""Models for event↔spot link proposals."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ProposalStatus = Literal["pending", "approved", "rejected"]


class EventSpotProposalIn(BaseModel):
    proposal_kind: Literal["event_spot_link"] = "event_spot_link"
    event_code: str = Field(..., min_length=1, max_length=64)
    event_start: date | None = None
    event_end: date | None = None
    spot_id: UUID
    public_label: str | None = None
    requested_action: str = "link_event_to_confirmed_spot"
    deep_link_policy: str = "do_not_publish_on_site_until_spotmap_confirms"
    notes: str | None = None


class EventSpotProposal(EventSpotProposalIn):
    proposal_id: UUID
    status: ProposalStatus = "pending"
    approved_at: datetime | None = None
    approved_by: str | None = None
    created_at: datetime
    updated_at: datetime

    @property
    def l2_signal_allowed(self) -> bool:
        """Calendar may plan deep-link only after human approve."""
        return self.status == "approved"


class EventSpotDecideIn(BaseModel):
    decision: Literal["approved", "rejected"]
    actor: str = Field(..., min_length=1)
    reason: str | None = None
    approve: bool = False
