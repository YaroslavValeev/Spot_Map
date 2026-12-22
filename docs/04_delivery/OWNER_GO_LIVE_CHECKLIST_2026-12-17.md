# Owner go-live checklist — SpotMap × Federation × M02

Дата: 2026-12-17  
Хост: `map.mywavewake.ru` → `62.113.42.227`  
API локально на сервере: `http://127.0.0.1:18081`  
Публично: `https://map.mywavewake.ru`

**Техническая выкладка кода/миграций 005+006 уже на prod.**  
Ниже — только шаги владельца (human gates + проверки).

Токен модерации: из `services/api/.env` на сервере → `MODERATION_TOKEN`.  
Заголовок для partnership/proposals: `X-Moderation-Token: <token>`

---

## 0. Быстрая проверка «сервис жив» (2 мин)

В браузере или curl:

| Что | URL |
|---|---|
| Карта | https://map.mywavewake.ru/ |
| Health API | https://map.mywavewake.ru/health  (не `/v1/health`) |
| Partners health | https://map.mywavewake.ru/v1/partners/health |
| Proposals health | https://map.mywavewake.ru/v1/proposals/health |
| M02 proposal | https://map.mywavewake.ru/v1/proposals?event_code=M02 |
| Overlay Аксаково | https://map.mywavewake.ru/v1/partners/by-entity?spot_id=7f20283a-7ef8-43f6-aa37-046447fcefe8 |
| Карточка Аксаково | https://map.mywavewake.ru/v1/public/places/7f20283a-7ef8-43f6-aa37-046447fcefe8?entity_type=spot |

Ожидание partners health:
- `ok: true`, `storage: "postgres"`, `map_tables_untouched: true`
- contracts = 4, **ни один не CONTRACTED/ACTIVE**

Ожидание M02:
- `proposal_id`: `6bc46b94-3f71-49bd-859b-1924d4bcffc4`
- `status`: `pending`
- `l2_signal_allowed`: `false`

UI: открыть карту → пин **Аксаково · Loaded** → в карточке блок **«Партнёрство ФВЛС»** (статус «Обнаружено»), pin не меняется.

---

## 1. Approve M02 (если подтверждаете link события со спотом)

Только если вы **лично** согласны связать M02 ↔ Loaded Аксаково.

```bash
# На сервере (SSH) или с машины с доступом к API + токену:
curl -sS -X POST \
  'https://map.mywavewake.ru/v1/proposals/6bc46b94-3f71-49bd-859b-1924d4bcffc4/decide' \
  -H 'Content-Type: application/json' \
  -H "X-Moderation-Token: $MODERATION_TOKEN" \
  -d '{
    "decision": "approved",
    "actor": "owner",
    "approve": true,
    "reason": "Owner approve M02 ↔ Loaded Aksakovo 2026-12-17"
  }'
```

Проверка после:
- https://map.mywavewake.ru/v1/proposals/6bc46b94-3f71-49bd-859b-1924d4bcffc4  
  → `status=approved`, `l2_signal_allowed=true`
- Тогда можно объявить в проект: **`SpotMap L2 linked`**
- Deep-link на сайте календаря — **отдельный шаг команды календаря** (мы его не трогаем)

Если **не** готовы — ничего не делайте; M02 остаётся pending.

---

## 2. Approve реального договора Федерации (не пилоты)

Пилоты сейчас: Sport Station NEGOTIATION, РГУФК PRELIMINARY, Энигма CONTACTED, Loaded DISCOVERED.  
**Не переводите их в CONTRACTED**, пока нет реального подписанного договора.

Список:
- https://map.mywavewake.ru/v1/partners/contracts

Когда есть реальный договор по `contract_id`:

```bash
curl -sS -X POST \
  "https://map.mywavewake.ru/v1/partners/contracts/<CONTRACT_ID>/status" \
  -H 'Content-Type: application/json' \
  -H "X-Moderation-Token: $MODERATION_TOKEN" \
  -d '{
    "new_status": "CONTRACTED",
    "actor": "owner",
    "approve": true,
    "reason": "Подписанный договор №… от …"
  }'
```

Проверка:
- тот же contract → `partner_status=CONTRACTED`, `is_binding=true`, `approved_at` заполнен
- карта/pin того же спота **не** должен «стать договором» сам по себе

---

## 3. Economy webhook (опционально, когда canon готов)

На сервере в `/var/www/spotmap/services/api/.env` добавить:

```env
ECONOMY_WEBHOOK_URL=https://<ваш-economy-endpoint>
```

Затем `systemctl restart spotmap`.

Проверка: https://map.mywavewake.ru/health → блок `partnership_registry.economy_webhook_configured: true`  
(экспорт usage всё равно только для CONTRACTED/ACTIVE и при известном `used_qty`)

Пока URL пуст — выкладка боевая и корректная (no-op).

---

## 4. Git (чтобы prod-код был в репозитории)

Код на сервере уже выложен; **в git ветке ещё не закоммичен**.  
Скажите агенту «закоммить и запушь» **или** сами:

```powershell
cd "F:\Проекты MyWave\NEW2026\Spot Map"
git checkout audit/spotmap-extreme-tz-2026-11-20
# stage только partnership/M02/docs (не data/raw_private, не секреты)
git add services/api/app/partnership services/api/app/event_proposals `
  services/api/app/main.py services/api/app/config.py `
  services/api/app/static/app.js services/api/app/static/styles.css `
  services/api/fixtures/partnership_pilots_v0.json `
  services/api/fixtures/event_proposals_m02_v0.json `
  services/api/tests/test_partnership.py services/api/tests/test_event_proposals.py `
  database/migrations/005_federation_partnership_draft.sql `
  database/migrations/006_event_spot_proposals.sql `
  docs/decisions/ADR-007-federation-infrastructure-contracts.md `
  docs/architecture/FEDERATION_PARTNERSHIP_DOMAIN.md `
  docs/architecture/schemas docs/architecture/M02_SPOTMAP_PROPOSAL_DRAFT.md `
  docs/04_delivery/FEDERATION_PARTNERSHIP_*.md `
  docs/04_delivery/M02_PROPOSAL_STATUS.md `
  docs/04_delivery/OWNER_GO_LIVE_CHECKLIST_2026-12-17.md `
  docs/00_product/DECISIONS.md
git status
git commit -m "feat: federation partnership registry + M02 event proposals on prod contour"
git push -u origin HEAD
```

---

## 5. Что НЕ нужно делать

- Не писать SQL вручную в `spots` / pins для M02 или договоров
- Не ставить CONTRACTED пилотам «для красоты»
- Не публиковать deep-link календаря до approve M02
- Не считать PRELIMINARY договором

---

## Итог: ваш минимум сегодня

1. Открыть ссылки из §0 — убедиться, что всё зелёное.  
2. Решить: approve M02 сейчас или позже (§1).  
3. Реальные договоры — только при наличии PDF/подписи (§2).  
4. Сказать «коммить» — чтобы репозиторий догнал prod (§4).
