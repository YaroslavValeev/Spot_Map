# Handoff для календаря ФВЛС — SpotMap L2 linked (M02)

Дата: 2026-12-22  
Сигнал: **`SpotMap L2 linked`**

## Подтверждённая связь

| Поле | Значение |
|---|---|
| event | M02 · 26–27.06.2027 |
| spot_id | `7f20283a-7ef8-43f6-aa37-046447fcefe8` |
| public_label | Аксаково · Loaded р. Уча |
| proposal_id | `6bc46b94-3f71-49bd-859b-1924d4bcffc4` |
| approved_by | owner |
| approved_at | 2026-12-20T10:55:19Z |

## API для календаря (read-only)

```http
GET https://map.mywavewake.ru/v1/public/event-spot-links?event_code=M02
```

Ожидание: `l2_signal = "SpotMap L2 linked"`, `count >= 1`, pending скрыты.

Карточка спота:
https://map.mywavewake.ru/v1/public/places/7f20283a-7ef8-43f6-aa37-046447fcefe8?entity_type=spot

Карта:
https://map.mywavewake.ru/

## Границы

- SpotMap **не** ставит deep-link на сайт календаря.
- Event link **не** означает партнёрский договор (`DISCOVERED` у Loaded остаётся).
- PRELIMINARY/карта ≠ CONTRACTED.
