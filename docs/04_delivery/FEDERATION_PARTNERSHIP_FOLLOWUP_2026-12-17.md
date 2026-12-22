# Partnership / M02 follow-up

Обновлено: 2026-12-22

## Сделано

| Компонент | Путь / endpoint |
|---|---|
| Partnership Registry | `/v1/partners/*` Postgres, migration 005 |
| Event↔spot proposal API | `/v1/proposals` (+ health, decide), migration 006 |
| Public L2 links | `GET /v1/public/event-spot-links` |
| Partner overlay | карточка, pin_kind не меняется |
| Event L2 overlay | карточка: «Связь с календарём ФВЛС» только для approved |
| Economy webhook stub | `ECONOMY_WEBHOOK_URL` (пусто = no-op) |

## Факт prod 2026-12-22

- M02 proposal `6bc46b94-…` **approved** → сигнал `SpotMap L2 linked` разрешён.
- Пилоты partnership **не** CONTRACTED/ACTIVE.
- Карта ≠ договор; event link ≠ договор.

## Ещё только у владельца / календаря

- Команда календаря: поставить deep-link M02 (handoff: `M02_CALENDAR_L2_HANDOFF_2026-12-22.md`)
- Human approve реальных договоров Федерации
- Боевой `ECONOMY_WEBHOOK_URL`
- Git commit/push новых правок — по явной команде
