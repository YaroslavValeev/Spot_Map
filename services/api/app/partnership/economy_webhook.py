"""Optional economy canon webhook after guarded usage export (ADR-007)."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from ..config import settings

logger = logging.getLogger(__name__)


def maybe_post_economy_export(
    *,
    usage_id: UUID,
    contract_id: UUID,
    used_qty: float | int | None,
    partner_status: str,
) -> dict[str, Any]:
    """POST export payload when ECONOMY_WEBHOOK_URL is set. Soft-fail on network errors."""
    url = (settings.economy_webhook_url or "").strip()
    if not url:
        return {"attempted": False, "reason": "ECONOMY_WEBHOOK_URL empty"}
    payload = {
        "canon": "ADR-007",
        "event": "usage.economy_export",
        "usage_id": str(usage_id),
        "contract_id": str(contract_id),
        "used_qty": used_qty,
        "partner_status": partner_status,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "rules": {
            "preliminary_blocked": True,
            "missing_used_qty_blocked": True,
        },
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "SpotMap-Partnership/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return {
                "attempted": True,
                "ok": True,
                "http_status": getattr(resp, "status", None) or 200,
            }
    except urllib.error.HTTPError as exc:
        logger.warning("economy webhook HTTP error: %s", exc)
        return {"attempted": True, "ok": False, "http_status": exc.code, "error": str(exc)}
    except Exception as exc:  # noqa: BLE001
        logger.warning("economy webhook failed: %s", exc)
        return {"attempted": True, "ok": False, "error": type(exc).__name__}
