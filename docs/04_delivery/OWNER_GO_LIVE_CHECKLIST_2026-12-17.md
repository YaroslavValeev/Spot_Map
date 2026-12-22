# Owner go-live checklist — SpotMap × Federation × M02

Обновлено: 2026-12-22  
Хост: `map.mywavewake.ru`  
Публично: `https://map.mywavewake.ru`

Код partnership + M02 API уже на prod. Git: ветка `audit/spotmap-extreme-tz-2026-11-20` запушена (`b57d982`). Новые правки L2 overlay/public endpoint — следующий деплой.

---

## 0. Проверка «сервис жив»

| Что | URL | Ожидание |
|---|---|---|
| Карта | https://map.mywavewake.ru/ | карта открывается |
| Health | https://map.mywavewake.ru/health | `status: ok` |
| Partners | https://map.mywavewake.ru/v1/partners/health | `storage: postgres`, 4 contracts, не CONTRACTED |
| M02 proposal | https://map.mywavewake.ru/v1/proposals?event_code=M02 | `status: approved`, `l2_signal_allowed: true` |
| L2 public | https://map.mywavewake.ru/v1/public/event-spot-links?event_code=M02 | после деплоя: `l2_signal: SpotMap L2 linked` |
| Overlay Аксаково | https://map.mywavewake.ru/v1/partners/by-entity?spot_id=7f20283a-7ef8-43f6-aa37-046447fcefe8 | DISCOVERED, не договор |
| Карточка | https://map.mywavewake.ru/v1/public/places/7f20283a-7ef8-43f6-aa37-046447fcefe8?entity_type=spot | published passport |

UI: пин Loaded Аксаково → «Партнёрство ФВЛС / Обнаружено»; после деплоя также «Связь с календарём ФВЛС / M02».

---

## 1. M02 — уже approved

Approve выполнен владельцем 2026-12-20. Повторно вызывать decide не нужно.  
Handoff календарю: `docs/04_delivery/M02_CALENDAR_L2_HANDOFF_2026-12-22.md`

---

## 2. Реальный договор Федерации

Список: https://map.mywavewake.ru/v1/partners/contracts  

Пилоты не переводить в CONTRACTED без подписанного договора.

```bash
curl -sS -X POST \
  "https://map.mywavewake.ru/v1/partners/contracts/<CONTRACT_ID>/status" \
  -H "Content-Type: application/json" \
  -H "X-Moderation-Token: $MODERATION_TOKEN" \
  -d "{\"new_status\":\"CONTRACTED\",\"actor\":\"owner\",\"approve\":true,\"reason\":\"Подписанный договор №…\"}"
```

Токен: `MODERATION_TOKEN` в `/var/www/spotmap/services/api/.env` на сервере.

---

## 3. Economy webhook (когда будет URL)

В `.env` на сервере: `ECONOMY_WEBHOOK_URL=https://…` → `systemctl restart spotmap`.  
Проверка: https://map.mywavewake.ru/v1/config/public → `partnership_registry.economy_webhook_configured: true`

---

## 4. Git

Новые файлы этого прохода ещё не закоммичены, пока нет команды «закоммить».

---

## Что не делать

- Не ставить CONTRACTED пилотам
- Не считать M02 link договором Loaded
- Не писать SQL в spots для календаря
