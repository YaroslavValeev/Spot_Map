-- Federation Partnership Registry (ADR-007)
-- Owner approved apply 2026-12-16. Creates federation_* only — does not alter map pins.
-- SpotMap PostGIS remains spatial SoT for Spot/Installation geometry.

BEGIN;

CREATE TABLE IF NOT EXISTS federation_organizations (
  organization_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  legal_name text NOT NULL,
  brand_name text,
  inn text,
  ogrn text,
  org_kind text NOT NULL DEFAULT 'other'
    CHECK (org_kind IN ('club_legal','school','university','facility','vendor','other')),
  partner_status text NOT NULL DEFAULT 'DISCOVERED'
    CHECK (partner_status IN (
      'DISCOVERED','CONTACTED','NEGOTIATION','PRELIMINARY',
      'CONTRACTED','ACTIVE','SUSPENDED','TERMINATED'
    )),
  notes text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS federation_contracts (
  contract_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid NOT NULL REFERENCES federation_organizations(organization_id),
  title text NOT NULL,
  contract_type text NOT NULL DEFAULT 'mixed'
    CHECK (contract_type IN ('facility_access','training_hours','equipment','mixed')),
  partner_status text NOT NULL
    CHECK (partner_status IN (
      'DISCOVERED','CONTACTED','NEGOTIATION','PRELIMINARY',
      'CONTRACTED','ACTIVE','SUSPENDED','TERMINATED'
    )),
  preliminary_only boolean NOT NULL DEFAULT false,
  valid_from date NOT NULL,
  valid_to date,
  approved_at timestamptz,
  approved_by text,
  notes text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (NOT (preliminary_only AND partner_status IN ('CONTRACTED','ACTIVE')))
);

CREATE TABLE IF NOT EXISTS federation_contract_spots (
  contract_id uuid NOT NULL REFERENCES federation_contracts(contract_id) ON DELETE CASCADE,
  spot_id uuid NOT NULL,
  PRIMARY KEY (contract_id, spot_id)
);

CREATE TABLE IF NOT EXISTS federation_contract_installations (
  contract_id uuid NOT NULL REFERENCES federation_contracts(contract_id) ON DELETE CASCADE,
  installation_id uuid NOT NULL,
  PRIMARY KEY (contract_id, installation_id)
);

CREATE TABLE IF NOT EXISTS federation_capacity_pools (
  capacity_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id uuid NOT NULL REFERENCES federation_contracts(contract_id) ON DELETE CASCADE,
  unit text NOT NULL
    CHECK (unit IN ('hour','session','lane_hour','boat_hour','installation_hour')),
  discipline_slugs text[] NOT NULL DEFAULT '{}',
  quantity_limit numeric,
  period text NOT NULL DEFAULT 'contract'
    CHECK (period IN ('week','month','season','contract')),
  tariff_json jsonb,
  resource_label text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS federation_usage_ledger (
  usage_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id uuid NOT NULL REFERENCES federation_contracts(contract_id) ON DELETE CASCADE,
  capacity_id uuid REFERENCES federation_capacity_pools(capacity_id),
  booked_qty numeric,
  used_qty numeric,
  period_start timestamptz,
  period_end timestamptz,
  federation_event_id text,
  evidence_note text,
  economy_exported boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS federation_safety_docs (
  safety_doc_id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  contract_id uuid REFERENCES federation_contracts(contract_id),
  spot_id uuid,
  installation_id uuid,
  document_kind text NOT NULL DEFAULT 'other'
    CHECK (document_kind IN ('insurance','act','rules','inspection','other')),
  valid_to date,
  verification_status text NOT NULL DEFAULT 'missing'
    CHECK (verification_status IN ('missing','submitted','verified','expired')),
  label text,
  created_at timestamptz NOT NULL DEFAULT now()
);

COMMIT;
