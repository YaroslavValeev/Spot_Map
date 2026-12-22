# M02 — SpotMap proposal (event ↔ spot link)

Статус: **approved / SpotMap L2 linked**  
Approve: owner, 2026-12-20  
Календарный deep-link: вне контура SpotMap

## Confirmed spot

| Поле | Значение |
|---|---|
| `spot_id` | `7f20283a-7ef8-43f6-aa37-046447fcefe8` |
| Публичная подпись | `Аксаково · Loaded р. Уча` |
| Карточка | `GET /v1/public/places/7f20283a-7ef8-43f6-aa37-046447fcefe8?entity_type=spot` |
| proposal_id | `6bc46b94-3f71-49bd-859b-1924d4bcffc4` |

## Контур API

- `GET/POST /v1/proposals`, `GET /v1/proposals/{id}`, `POST /v1/proposals/{id}/decide`
- Публичный L2: `GET /v1/public/event-spot-links?event_code=M02` (только approved)
- Таблица: `spotmap_event_spot_proposals` (migration 006)

## Tracking

См. `docs/04_delivery/M02_PROPOSAL_STATUS.md` и `docs/04_delivery/M02_CALENDAR_L2_HANDOFF_2026-12-22.md`.
