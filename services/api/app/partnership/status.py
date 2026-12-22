"""Partnership status machine — ADR-007."""

from __future__ import annotations

PARTNER_STATUSES: tuple[str, ...] = (
    "DISCOVERED",
    "CONTACTED",
    "NEGOTIATION",
    "PRELIMINARY",
    "CONTRACTED",
    "ACTIVE",
    "SUSPENDED",
    "TERMINATED",
)

# Allowed directed edges. PRELIMINARY is never a shortcut to ACTIVE.
_ALLOWED: dict[str, frozenset[str]] = {
    "DISCOVERED": frozenset({"CONTACTED", "TERMINATED"}),
    "CONTACTED": frozenset({"NEGOTIATION", "SUSPENDED", "TERMINATED"}),
    "NEGOTIATION": frozenset({"PRELIMINARY", "CONTRACTED", "SUSPENDED", "TERMINATED"}),
    "PRELIMINARY": frozenset({"NEGOTIATION", "CONTRACTED", "SUSPENDED", "TERMINATED"}),
    "CONTRACTED": frozenset({"ACTIVE", "SUSPENDED", "TERMINATED"}),
    "ACTIVE": frozenset({"SUSPENDED", "TERMINATED", "CONTRACTED"}),
    "SUSPENDED": frozenset({"NEGOTIATION", "CONTRACTED", "ACTIVE", "TERMINATED"}),
    "TERMINATED": frozenset(),  # terminal unless explicit reopen policy later
}


class PartnerStatusError(ValueError):
    pass


def can_transition(current: str, new: str) -> bool:
    if current not in PARTNER_STATUSES or new not in PARTNER_STATUSES:
        return False
    if current == new:
        return True
    return new in _ALLOWED.get(current, frozenset())


def assert_transition(current: str, new: str) -> None:
    if current not in PARTNER_STATUSES:
        raise PartnerStatusError(f"unknown current status: {current}")
    if new not in PARTNER_STATUSES:
        raise PartnerStatusError(f"unknown new status: {new}")
    if not can_transition(current, new):
        raise PartnerStatusError(f"illegal transition {current} → {new}")
    # Hard product rule: negotiations / preliminary are not a signed contract.
    if new == "CONTRACTED" and current in {"DISCOVERED", "CONTACTED"}:
        raise PartnerStatusError(
            "cannot jump to CONTRACTED without NEGOTIATION or PRELIMINARY"
        )


def is_binding_contract(status: str) -> bool:
    """True only for statuses that mean a real contract exists."""
    return status in {"CONTRACTED", "ACTIVE", "SUSPENDED"}


def allows_economy_export(status: str, *, preliminary_only: bool) -> bool:
    if preliminary_only:
        return False
    return status in {"CONTRACTED", "ACTIVE"}
