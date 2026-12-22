# Partnership / M02 follow-up (2026-12-17)

Владелец: «Выполняйте всё что в ваших силах».

## Сделано в этом проходе

| Компонент | Путь / endpoint |
|---|---|
| Event↔spot proposal API | `/v1/proposals` (+ health, decide) |
| M02 fixture (pending) | `services/api/fixtures/event_proposals_m02_v0.json` |
| SQL | `database/migrations/006_event_spot_proposals.sql` |
| Partner overlay (read-only) | `GET /v1/partners/by-entity` |
| UI карточки | `static/app.js` + `styles.css` — блок «Партнёрство ФВЛС», pin_kind не меняется |
| Economy webhook stub | `ECONOMY_WEBHOOK_URL` (пусто = no-op); вызов после guarded export |

## Жёсткие границы (не нарушены)

- M02 остаётся **pending** до human `approve=true` → сигнала `SpotMap L2 linked` **нет**.
- Пилоты partnership **не** CONTRACTED/ACTIVE.
- Карта ≠ договор; overlay отдельно от pin.

## Ещё только у владельца

- Human approve M02 (`POST /v1/proposals/{id}/decide` с `approve=true`)
- Human approve реальных договоров Федерации
- Задать боевой `ECONOMY_WEBHOOK_URL` когда economy canon готов
- Git commit/push локальных изменений (по явной команде)
