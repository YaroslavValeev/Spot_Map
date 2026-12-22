"""Event ↔ confirmed spot proposals (M02). Human approve required; no auto L2."""

from .store import EventProposalStore, get_store

__all__ = ["EventProposalStore", "get_store"]
