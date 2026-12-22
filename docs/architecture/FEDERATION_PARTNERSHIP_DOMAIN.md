# Federation Partnership Domain — SpotMapExtreme × Club Box

Канон: `docs/decisions/ADR-007-federation-infrastructure-contracts.md`.  
Дата: 2026-12-15.

## 1. Роли слоёв

```text
┌─────────────────────────────────────────────────────────────┐
│  Federation Calendar / Economy Canon                        │
│  (события ФВЛС, учёт предоставленных ресурсов)              │
└─────────────▲───────────────────────────────▲───────────────┘
              │ contract_id / usage events    │
┌─────────────┴──────────────┐   ┌────────────┴────────────────┐
│ Partnership Registry SoT   │   │ Club Box (org interaction)  │
│ Contract, Capacity, Usage  │◄─►│ Organization, Club ops,     │
│ PartnerStatus, Tariffs     │   │ booking gateway (club-side) │
└─────────────▲──────────────┘   └────────────▲────────────────┘
              │ spot_id / installation_id / boat_id / club_id
┌─────────────┴───────────────────────────────────────────────┐
│ SpotMapExtreme — spatial SoT                                 │
│ Spot, Cable Installation, Boat(geo), public passports, map   │
└─────────────────────────────────────────────────────────────┘
```

## 2. Сущности и поля (черновик)

### Organization
- `organization_id` (UUID)
- `legal_name`, `brand_name?`
- `inn?`, `ogrn?` (tri-state: missing ≠ false)
- `org_kind`: club_legal | school | university | facility | vendor | other
- `partner_status` (enum ADR-007)
- `spotmap_club_ids[]`, contacts, source/confidence

### Contract
- `contract_id` (UUID)
- `organization_id` (required)
- `partner_status` at signing path must reach `CONTRACTED` before `ACTIVE`
- `title`, `contract_type` (facility_access | training_hours | equipment | mixed)
- `valid_from`, `valid_to`, `terminated_at?`
- `preliminary_only` boolean — true для PRELIMINARY artifacts (не путать с CONTRACTED)
- `documents[]` (storage refs, not secrets in git)
- `calendar_event_ids[]` (ФВЛС)
- `economy_export_status`

### ContractScope (N)
Связь договора с инфраструктурой:
- `spot_id?`, `installation_id?`, `boat_id?`, `club_id?`
- `resource_label` (напр. «дорожка 3», «катер Axis», «реверс #2»)
- `notes`

### CapacityPool
- `capacity_id`, `contract_id`
- `unit`: hour | session | lane_hour | boat_hour | installation_hour
- `discipline_slugs[]` (из каталога SpotMap, универсально)
- `quantity_limit?`, `period` (week | month | season | contract)
- `tariff_json` (цена, льгота, лимит) — без выдуманных цифр в SoT без источника

### UsageLedger
- `usage_id`, `contract_id`, `capacity_id?`
- `booked_qty`, `used_qty` (раздельно; null = unknown)
- `occurred_at` / `period_start`–`period_end`
- `federation_event_id?`
- `evidence_ref?`
- export flag → economy canon

### SafetyCompliance (на Spot или Installation, ссылка из Contract)
- `document_kind`: insurance | act | rules | inspection | other
- `valid_to?`, `verification_status`: missing | submitted | verified | expired
- **не** является SpotScore

## 3. Статусная машина партнёрства

```text
DISCOVERED → CONTACTED → NEGOTIATION → PRELIMINARY → CONTRACTED → ACTIVE
                                              ↓             ↓
                                         SUSPENDED ←────────┘
                                              ↓
                                         TERMINATED
```

- Из `NEGOTIATION` нельзя прыгнуть в `ACTIVE`.
- `PRELIMINARY` не открывает economy export как «исполненный договор».
- Карта SpotMap показывает инфраструктуру независимо от этой машины.

## 4. Сценарии P0

### 4.1 Sport Station
- SpotMap: Spot (+ возможно Boat geo base).
- Club Box: Club ops / booking.
- Registry: Organization + Contract на часы/сеты; UsageLedger booked/used.

### 4.2 Бассейн РГУФК
- Spot = бассейн/дорожки (физический объект).
- Organization = правообладатель/арендодатель.
- Capacity = lane_hour; Contract может быть сезонный; safety docs обязательны к учёту статуса, не к публикации пина.

### 4.3 Катерные клубы
- Boat ∈ SpotMap asset; EquipmentOwner может быть третье юрлицо.
- Contract scope на Boat и/или Spot акватории.

### 4.4 Электротяга
- N× `cable_installation_id` в ContractScope.
- Оператор (Club) ≠ владелец установок (EquipmentOwner) — допустимо.

### 4.5 Межсезонная база
- Отдельный Spot или indoor facility; Contract с окном `valid_from`–`valid_to`.
- Долгое `PRELIMINARY` допустимо и должно так и отображаться.

## 5. Интеграция с календарём и экономикой

| Поток | Правило |
|---|---|
| Календарь ФВЛС → Contract | событие ссылается на `contract_id` + `spot_id`; без договора — только venue hint |
| UsageLedger → Economy | только для `CONTRACTED`/`ACTIVE` и подтверждённого used_qty; booked без used ≠ расход |
| SpotMap map pins | не читают partner_status как «член Федерации» |

## 6. API (целевой, не реализованный в MVP карты)

Предложение (Club Box / Partnership service):

- `POST /v1/partners/organizations`
- `POST /v1/partners/contracts` (+ proposal/approve)
- `POST /v1/partners/contracts/{id}/capacity`
- `POST /v1/partners/contracts/{id}/usage`
- `GET  /v1/partners/contracts?status=&spot_id=&organization_id=`
- Webhook/event → economy canon

Создание — через API/UI + human approve; **не** прямой SQL в production.

## 7. Definition of Done (документарный этап)

- [x] ADR-007 принят как канон границ
- [x] Статусы партнёрства зафиксированы
- [x] Разделение Spot/Club/Org/Operator/EquipmentOwner/Contract
- [x] Shared JSON Schema draft в `docs/architecture/schemas/`
- [x] Зеркало ADR в Club Box
- [x] Proposal API + human approve path (+ Postgres persist на prod)
- [x] Пилоты: Sport Station, РГУФК, 1 cable, Loaded Аксаково (не CONTRACTED)
