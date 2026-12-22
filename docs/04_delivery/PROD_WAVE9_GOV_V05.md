# WAVE9 — WaterSki Russia GOV v0.5 (2026-11-26)

Пакет архивирован в `data/imports/WaterSki_Russia_GOV_v0.5_2026-11-26/`.

## Published (новые)

| Спот | GPS | Источник |
|---|---|---|
| Wakesurfme | 57.757062, 40.914379 | GOV coords / яхт-клуб Правый Берег |
| ENSOPARK Архангельск | 64.506504, 40.565630 | place/Wikimapia Волохница |
| PS Wake / Орёл | 52.919163, 36.046339 | оз. Светлая жизнь |

## GPS fix (без нового пина)

| Спот | Было | Стало |
|---|---|---|
| DaWinch Wake Park — Волгоград | 48.708191, 44.515335 (центр) | 48.855089, 44.642004 (Латошинка, Прохладная 6/1) |
| Magnetic Wake Park | 53.195626, 50.101493 | 53.129546, 49.949369 (Самарское ш. 4 / оз. Орлово) |

## Already on map (не дублировали)

Wake Flow, Залив, Arena Wake, Kraskovo, Aistovo, SipaWake, Kingwinch Кронштадт/Мяглово, Темп, Луки Парк, Вега/Альфа/Строгино/Дамба и др.

## Hold

18 новых без pier GPS (лагери, школы, каталоги без координат). Матрица 89 / Legal / Procurement / Statistics / Surf crosswalk — справочные листы, не map pins.

Файл: `tmp/prod_wave9_gov_v05.sql`

## Applied

- Production SQL applied 2026-11-26 (WAVE9 COMMIT ok).
- Post-apply DB: target GPS confirmed for DaWinch, Magnetic, Wakesurfme, ENSOPARK Архангельск, PS Wake / Орёл.
- API `/v1/map/points`: 210 pins; WAVE9 entities visible with correct coords.
- Archive: `data/imports/WaterSki_Russia_GOV_v0.5_2026-11-26/`.

## Definition of Done

- [x] Pack archived under `data/imports/`
- [x] Anti-dupe: already-on-map GOV geojson entities not re-inserted
- [x] Only address/pier-level GPS published; matrix/legal/procurement/stats = reference only
- [x] Bad GPS fixed for same entity (DaWinch, Magnetic)
- [x] Prod publish + API smoke check
