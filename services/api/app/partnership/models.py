"""Pydantic models for Partnership Registry draft API."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from .status import PARTNER_STATUSES, allows_economy_export, is_binding_contract

OrgKind = Literal["club_legal", "school", "university", "facility", "vendor", "other"]
ContractType = Literal["facility_access", "training_hours", "equipment", "mixed"]
CapacityUnit = Literal["hour", "session", "lane_hour", "boat_hour", "installation_hour"]
CapacityPeriod = Literal["week", "month", "season", "contract"]


class OrganizationIn(BaseModel):
    legal_name: str = Field(..., min_length=1)
    brand_name: str | None = None
    inn: str | None = None
    ogrn: str | None = None
    org_kind: OrgKind = "other"
    partner_status: str = "DISCOVERED"
    spotmap_club_ids: list[UUID] = Field(default_factory=list)
    notes: str | None = None

    @field_validator("partner_status")
    @classmethod
    def _status_ok(cls, v: str) -> str:
        if v not in PARTNER_STATUSES:
            raise ValueError(f"invalid partner_status: {v}")
        return v


class Organization(OrganizationIn):
    organization_id: UUID
    created_at: datetime
    updated_at: datetime


class ContractIn(BaseModel):
    organization_id: UUID
    title: str = Field(..., min_length=1)
    contract_type: ContractType = "mixed"
    partner_status: str = "NEGOTIATION"
    valid_from: date
    valid_to: date | None = None
    preliminary_only: bool = False
    spot_ids: list[UUID] = Field(default_factory=list)
    club_ids: list[UUID] = Field(default_factory=list)
    installation_ids: list[UUID] = Field(default_factory=list)
    boat_ids: list[UUID] = Field(default_factory=list)
    federation_calendar_event_ids: list[str] = Field(default_factory=list)
    notes: str | None = None

    @field_validator("partner_status")
    @classmethod
    def _status_ok(cls, v: str) -> str:
        if v not in PARTNER_STATUSES:
            raise ValueError(f"invalid partner_status: {v}")
        return v


class Contract(ContractIn):
    contract_id: UUID
    created_at: datetime
    updated_at: datetime
    approved_at: datetime | None = None
    approved_by: str | None = None

    @property
    def is_binding(self) -> bool:
        return is_binding_contract(self.partner_status) and not self.preliminary_only

    @property
    def economy_export_allowed(self) -> bool:
        return allows_economy_export(
            self.partner_status, preliminary_only=self.preliminary_only
        )


class StatusChangeIn(BaseModel):
    new_status: str
    reason: str = Field(..., min_length=3)
    actor: str = Field(default="moderator", min_length=1)
    approve: bool = False

    @field_validator("new_status")
    @classmethod
    def _status_ok(cls, v: str) -> str:
        if v not in PARTNER_STATUSES:
            raise ValueError(f"invalid new_status: {v}")
        return v


class CapacityIn(BaseModel):
    contract_id: UUID
    unit: CapacityUnit
    discipline_slugs: list[str] = Field(default_factory=list)
    quantity_limit: float | None = None
    period: CapacityPeriod = "contract"
    tariff: dict[str, Any] | None = None
    resource_label: str | None = None


class CapacityPool(CapacityIn):
    capacity_id: UUID
    created_at: datetime


class UsageIn(BaseModel):
    contract_id: UUID
    capacity_id: UUID | None = None
    booked_qty: float | None = None
    used_qty: float | None = None
    period_start: datetime | None = None
    period_end: datetime | None = None
    federation_event_id: str | None = None
    evidence_note: str | None = None


class UsageLedgerEntry(UsageIn):
    usage_id: UUID
    created_at: datetime
    economy_exported: bool = False


class SafetyDocIn(BaseModel):
    spot_id: UUID | None = None
    installation_id: UUID | None = None
    contract_id: UUID | None = None
    document_kind: Literal["insurance", "act", "rules", "inspection", "other"] = "other"
    valid_to: date | None = None
    verification_status: Literal["missing", "submitted", "verified", "expired"] = "missing"
    label: str | None = None


class SafetyDoc(SafetyDocIn):
    safety_doc_id: UUID
    created_at: datetime


class ExpiryItem(BaseModel):
    contract_id: UUID
    title: str
    partner_status: str
    valid_to: date
    days_remaining: int
