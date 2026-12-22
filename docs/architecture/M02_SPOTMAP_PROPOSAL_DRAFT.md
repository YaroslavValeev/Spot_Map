# M02 — SpotMap proposal draft (event ↔ spot link)

Статус: **API ready / proposal pending human approve** (не L2 linked)  
Дата черновика: 2026-12-09  
Источник запроса: команда календаря / Extreme → SpotMap  
Правило: spot уже confirmed; **не писать в prod DB SQL-ом**.

## Цель

Связать событие **M02 (26–27.06.2027)** со спотом Loaded Аксаково через proposal-контур SpotMap (API/UI + human approve), без прямого SQL в production.

## Confirmed spot

| Поле | Значение |
|---|---|
| `spot_id` | `7f20283a-7ef8-43f6-aa37-046447fcefe8` |
| Публичная подпись | `Аксаково · Loaded р. Уча` |
| Карточка | `GET /v1/public/places/7f20283a-7ef8-43f6-aa37-046447fcefe8?entity_type=spot` |
| Карта | MyWave spot map / map.mywavewake.ru |

## JSON-payload (для API / штатной формы)

```json
{
  "proposal_kind": "event_spot_link",
  "event_code": "M02",
  "event_dates": {
    "start": "2027-06-26",
    "end": "2027-06-27"
  },
  "spot_id": "7f20283a-7ef8-43f6-aa37-046447fcefe8",
  "public_label": "Аксаково · Loaded р. Уча",
  "requested_action": "link_event_to_confirmed_spot",
  "deep_link_policy": "do_not_publish_on_site_until_spotmap_confirms",
  "notes": "Owner/calendar request 2026-12-09. Spot already published; create proposal via API/UI only; human approve required."
}
```

## Инструкция команде SpotMap

1. Принять payload выше (или заполнить штатную форму proposal тем же набором полей).
2. Создать proposal **через API/UI SpotMap**, не SQL.
3. Выполнить **human approve** в контуре SpotMap.
4. Вернуть: `proposal_id`, дата approve, статус.
5. Deep-link на сайте календаря **не трогать**, пока SpotMap не подтвердит link.
6. После approve сообщить в проект: `SpotMap L2 linked` — тогда можно планировать ссылку в календаре.

## Контур API (факт 2026-12-17)

- `GET/POST /v1/proposals`, `GET /v1/proposals/{id}`, `POST /v1/proposals/{id}/decide`
- Таблица: `spotmap_event_spot_proposals` (migration 006)
- Fixture M02 создаёт **pending**; `l2_signal_allowed` только после human `approve=true`
- Deep-link календаря по-прежнему не трогаем до approve

## Tracking

См. `docs/04_delivery/M02_PROPOSAL_STATUS.md`.
