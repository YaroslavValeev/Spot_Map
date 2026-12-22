# Единый список SpotMap / WaterSki GOV v0.5 — 2026-11-26

## Файлы

1. **`SpotMap_List_name_city_subject_disciplines_contact_2026-11-26.csv`** — основной (5 колонок):
   - `name` — название
   - `city` — город / н.п.
   - `subject_rf` — субъект РФ
   - `disciplines` — дисциплины
   - `contact` — один лучший контакт (приоритет: телефон → Telegram → email → сайт → VK)

2. **`SpotMap_Unified_List_2026-11-26.csv`** — полный с метаданными:
   - + `contact_type`, `on_map`, `spot_id`, `source`

## Состав

- Пины карты MyWave (spots + cable installations, без дубля parent/installation) ≈ 209.
- Записи GOV registry v0.5, которых ещё нет на карте (федерации, кандидаты, объекты без GPS).

## Источники контактов

- `spot_public_profiles` + `staging_candidates` (prod)
- fallback: GOV registry (телефон → Telegram → email → сайт → VK)

Город/субъект для пинов карты берутся из адреса на карте; GOV только если адреса нет.

Пустые поля = неизвестно (missing ≠ false).
