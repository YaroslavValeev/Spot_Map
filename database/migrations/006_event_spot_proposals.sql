-- Event ↔ confirmed spot proposals (M02 contour).
-- Does not alter map pins. Approve is human-gated. L2 signal only after approve.
-- Owner standing OK 2026-12-17 («всё что в ваших силах»).

BEGIN;

CREATE TABLE IF NOT EXISTS spotmap_event_spot_proposals (
  proposal_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  proposal_kind text NOT NULL DEFAULT 'event_spot_link'
    CHECK (proposal_kind IN ('event_spot_link')),
  event_code text NOT NULL,
  event_start date,
  event_end date,
  spot_id uuid NOT NULL,
  public_label text,
  requested_action text NOT NULL DEFAULT 'link_event_to_confirmed_spot',
  deep_link_policy text NOT NULL DEFAULT 'do_not_publish_on_site_until_spotmap_confirms',
  notes text,
  status text NOT NULL DEFAULT 'pending'
    CHECK (status IN ('pending','approved','rejected')),
  approved_at timestamptz,
  approved_by text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (event_code, spot_id)
);

CREATE INDEX IF NOT EXISTS ix_event_spot_proposals_status
  ON spotmap_event_spot_proposals (status);

CREATE INDEX IF NOT EXISTS ix_event_spot_proposals_spot
  ON spotmap_event_spot_proposals (spot_id);

COMMIT;
