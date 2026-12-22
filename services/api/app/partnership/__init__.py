"""Federation Partnership Registry — draft contour (in-memory by default).

Canonical rules: docs/decisions/ADR-007-federation-infrastructure-contracts.md
Does not write to SpotMap production PostGIS.
"""

from .status import PARTNER_STATUSES, PartnerStatusError, assert_transition, can_transition
from .store import PartnershipStore, get_store

__all__ = [
    "PARTNER_STATUSES",
    "PartnerStatusError",
    "assert_transition",
    "can_transition",
    "PartnershipStore",
    "get_store",
]
