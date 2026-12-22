# M02 proposal status (SpotMap contour)

Обновлено: 2026-12-22

| Поле | Значение |
|---|---|
| Event | M02, 26–27.06.2027 |
| spot_id | `7f20283a-7ef8-43f6-aa37-046447fcefe8` |
| public_label | Аксаково · Loaded р. Уча |
| spot confirmed | **yes** (published pin) |
| proposal API | **yes** — `POST/GET /v1/proposals`, `POST …/decide` |
| public L2 read | `GET /v1/public/event-spot-links?event_code=M02` |
| proposal_id | `6bc46b94-3f71-49bd-859b-1924d4bcffc4` |
| status | **approved** |
| human approve | `owner`, `2026-12-20T10:55:19Z` (reason: Owner approve M02 ↔ Loaded Aksakovo 2026-12-19) |
| l2_signal_allowed | **true** |
| project signal | **`SpotMap L2 linked`** |
| deep-link on calendar site | **not touched** (ставит команда календаря) |

## Проверка

- https://map.mywavewake.ru/v1/proposals?event_code=M02
- https://map.mywavewake.ru/v1/public/event-spot-links?event_code=M02
- Карточка: https://map.mywavewake.ru/ → Аксаково / Loaded → блок «Связь с календарём ФВЛС»

## Что сделано SpotMap-командой

1. Штатный proposal API + migration 006.
2. Human approve выполнен владельцем.
3. Публичный read-only endpoint отдаёт только approved links.
4. Deep-link календаря SpotMap не публикует.

## Что остаётся команде календаря

Поставить deep-link на сайт календаря, опираясь на `proposal_id` и `spot_id`.  
Партнёрский договор Loaded при этом остаётся `DISCOVERED` — link события ≠ CONTRACTED.
