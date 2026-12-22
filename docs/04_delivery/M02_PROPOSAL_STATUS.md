# M02 proposal status (SpotMap contour)

Обновлено: 2026-12-17

| Поле | Значение |
|---|---|
| Event | M02, 26–27.06.2027 |
| spot_id | `7f20283a-7ef8-43f6-aa37-046447fcefe8` |
| public_label | Аксаково · Loaded р. Уча |
| spot confirmed | **yes** (published pin) |
| proposal API | **yes** — `POST/GET /v1/proposals`, `POST …/decide` |
| proposal created | seed fixture `event_proposals_m02_v0` → status **pending** |
| proposal_id | `6bc46b94-3f71-49bd-859b-1924d4bcffc4` (prod, pending) |
| human approve date | — (нужен `approve=true`) |
| deep-link on calendar site | **not touched** |
| project signal | **не** `SpotMap L2 linked` |

## Что сделано SpotMap-командой

1. Handoff + JSON payload сохранены.
2. Штатный proposal API без SQL в map-tables.
3. Миграция `006_event_spot_proposals.sql`.
4. Fixture M02 создаёт **pending** proposal (не approved).

## Что нужно владельцу (human)

```http
POST /v1/proposals/{proposal_id}/decide
X-Moderation-Token: …
{ "decision": "approved", "actor": "owner", "approve": true, "reason": "…" }
```

Только после этого можно объявить `SpotMap L2 linked` и планировать deep-link календаря.
