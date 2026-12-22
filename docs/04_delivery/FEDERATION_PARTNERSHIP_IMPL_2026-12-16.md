# Partnership Registry — реализация + prod apply (2026-12-16)

## Статус

**Applied on prod** (владелец OK 2026-12-16): migration `005`, package deploy, `spotmap` restart.  
Storage: **postgres** (`partnership_use_postgres=true`). Map tables untouched.

Prod verify (`GET /v1/partners/health`):
- `ok=true`, `storage=postgres`, counts: orgs 4 / contracts 4 / capacities 4 / usages 0 / safety_docs 5
- Пилоты: NEGOTIATION, PRELIMINARY, CONTACTED, DISCOVERED — **ни один не CONTRACTED/ACTIVE**

## Сделано

| Компонент | Путь |
|---|---|
| Статусная машина + store + API | `services/api/app/partnership/` |
| Postgres store | `services/api/app/partnership/pg_store.py` |
| Пилоты (synthetic) | `services/api/fixtures/partnership_pilots_v0.json` |
| Тесты | `services/api/tests/test_partnership.py` |
| SQL migration | `database/migrations/005_federation_partnership_draft.sql` (**applied on prod**) |
| Флаги | `PARTNERSHIP_REGISTRY_ENABLED`, `PARTNERSHIP_USE_POSTGRES=true` на prod |

### API

- `GET /v1/partners/health`
- `GET /v1/partners/statuses`
- `GET/POST /v1/partners/organizations`
- `GET/POST /v1/partners/contracts`
- `POST /v1/partners/contracts/{id}/status` — `CONTRACTED`/`ACTIVE` требуют `approve=true`
- `POST /v1/partners/contracts/{id}/capacity`
- `POST /v1/partners/usage` + `…/export-economy`
- `GET /v1/partners/contracts/expiring`
- `GET /v1/partners/audit`

### Пилоты

1. Sport Station → Spot `33f741d6-…` — `NEGOTIATION`
2. РГУФК бассейн — `PRELIMINARY` + `preliminary_only=true`
3. Электротяга / Энигма installation `bcd918af-…` — `CONTACTED`
4. Loaded Аксаково `7f20283a-…` + calendar hint `M02` — `DISCOVERED`

## Проверка

```powershell
cd services/api
python -m unittest tests.test_partnership -v
```

Prod: `curl http://127.0.0.1:18081/v1/partners/health`

## Follow-up 2026-12-17

См. `FEDERATION_PARTNERSHIP_FOLLOWUP_2026-12-17.md`:
- UI overlay партнёрства на карточке (pin_kind без изменений) — сделано
- Economy webhook stub (`ECONOMY_WEBHOOK_URL`) — сделано
- M02 proposal API + pending fixture — сделано

## Ещё только у владельца

- Human approve реальных договоров (не synthetic pilots)
- Боевой URL economy canon
- Календарный deep-link M02 — команда календаря (SpotMap L2 уже approved)
