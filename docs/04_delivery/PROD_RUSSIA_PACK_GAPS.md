# Прод-синк: пробелы из Russia Research pack (2026-11-23)

**SQL:** `tmp/prod_russia_pack_gaps.sql`  
**SHA256:** `8E09FE5318D3DE99D6F2F9B0D9C1D7F821CA156E84D3371B2CB573DE7E9BE85A`  
**Хост:** `62.113.42.227` / `spotmap-postgis`

## Что добавляет (12)

| Имя | GPS (lat,lng) | Primary (ожид.) |
|---|---|---|
| Wake и Вёсла — Вереск | 60.248424, 29.782923 | cable_reverse |
| РЗН Wake Park | 54.644722, 39.725833 | cable_reverse |
| Залив Wake Park | 56.140049, 47.234303 | cable_reverse |
| ЗаАзяково Wake Park | 56.626282, 47.655958 | cable_reverse (сайт: временно не работает → status unknown) |
| Ростов Вейк Парк | 47.276866, 39.715848 | cable_ring |
| South Wake Park | 45.231018, 39.023119 | cable_ring |
| WAKE Park Екатеринбург (SWAT) | 56.916974, 60.677918 | cable_reverse |
| Дамба Wake Park | 55.112591, 61.319546 | cable_ring |
| Wake Park На старте | 54.998081, 82.917582 | cable_reverse |
| Буксир (Абакан) | 53.727585, 91.478152 | cable_reverse |
| Курай Вейк Парк — Банное | 53.59034, 58.58182 | cable_reverse |
| Территория ветра | 46.3351, 48.0085 | cable_reverse |

## Не публиковали из grade A

- **Вейк-парк Пирогово** — уже на карте как `Flat Wake Park`
- **Супер Вейк Парк — Астрахань** — нет отдельного pier GPS (не путать с Территорией ветра)

## Pack notes

Файлы в `%TEMP%` пришли с перепутанными расширениями. Канон содержимого:

- полный JSON → `build_registry.py` (misnamed)
- runbook → `validate_registry.py`
- README → `staging_only.ndjson`
- summary → `spot_candidates.csv` (JSON)
- candidates NDJSON → `quality_audit.json`

В пакете `missing_coords: 113/114` — GPS добиты OSINT listings, не pier survey.

---

## Команды

### Windows → сервер

```powershell
scp -i "$env:USERPROFILE\.ssh\id_ed25519" "F:\Проекты MyWave\NEW2026\Spot Map\tmp\prod_russia_pack_gaps.sql" root@62.113.42.227:/tmp/prod_russia_pack_gaps.sql
```

### Сервер (Docker)

```bash
set -euo pipefail
STAMP=$(date +%F_%H%M)
DB_CONTAINER=spotmap-postgis
DB_USER=spotmap
DB_NAME=spotmap

test -f /tmp/prod_russia_pack_gaps.sql
sha256sum /tmp/prod_russia_pack_gaps.sql
# ожидаемо: 8e09fe5318d3de99d6f2f9b0d9c1d7f821ca156e84d3371b2cb573de7e9be85a

docker exec -t "$DB_CONTAINER" pg_dump -U "$DB_USER" -Fc "$DB_NAME" > "/tmp/spotmap_backup_russia_pack_${STAMP}.dump"
docker cp /tmp/prod_russia_pack_gaps.sql "$DB_CONTAINER":/tmp/prod_russia_pack_gaps.sql
docker exec -i "$DB_CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 -f /tmp/prod_russia_pack_gaps.sql
```

### Проверка

```bash
docker exec -i spotmap-postgis psql -U spotmap -d spotmap -c "
SELECT display_name, ST_Y(point::geometry) lat, ST_X(point::geometry) lng
FROM spots
WHERE display_name IN (
  'Wake и Вёсла — Вереск','РЗН Wake Park','Залив Wake Park','ЗаАзяково Wake Park',
  'Ростов Вейк Парк','South Wake Park','WAKE Park Екатеринбург (SWAT)','Дамба Wake Park',
  'Wake Park На старте','Буксир (Абакан)','Курай Вейк Парк — Банное','Территория ветра'
)
ORDER BY display_name;
"
```
