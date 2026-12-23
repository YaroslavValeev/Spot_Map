-- Run as an explicit deployment migration. Never remove historical records on rollback.
CREATE TABLE IF NOT EXISTS fvls_place_proposals (
    event_id uuid PRIMARY KEY,
    spot_id uuid NOT NULL REFERENCES spots(id),
    club_id uuid,
    installation_id uuid REFERENCES cable_installations(id),
    disciplines jsonb NOT NULL,
    verification_status text NOT NULL,
    usage_status text NOT NULL CHECK (usage_status IN
      ('proposed','reviewing','negotiating','confirmed','rejected','replaced')),
    revision integer NOT NULL CHECK (revision > 0),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS fvls_place_proposal_history (
    event_id uuid NOT NULL,
    revision integer NOT NULL,
    snapshot jsonb NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (event_id, revision)
);

CREATE TABLE IF NOT EXISTS fvls_place_outbox (
    event_id uuid NOT NULL,
    revision integer NOT NULL,
    topic text NOT NULL,
    payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (event_id, revision)
);
