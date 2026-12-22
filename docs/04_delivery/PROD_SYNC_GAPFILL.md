# Синк локальных пинов → map.mywavewake.ru

**Дата:** 2026-11-22  
**Хост:** `map.mywavewake.ru` → `62.113.42.227`  
**SQL-пакет (локально):** `tmp/prod_gap_secretspot_mywave_laguna.sql`  
**SHA256:** `C97161AA00EA8DE4206F6266C82DD880E2310856A9520BF1C9EE683CAA18D0E6`

Добавляет/обновляет: SecretSpot, MyWave Wake, Лагуна (Хабаровск), Ensopark Wake, WAKE52 + staging disciplines.

---

## A. С вашего Windows (загрузить SQL на сервер)

В PowerShell:

```powershell
scp "F:\Проекты MyWave\NEW2026\Spot Map\tmp\prod_gap_secretspot_mywave_laguna.sql" USER@62.113.42.227:/tmp/prod_gap_secretspot_mywave_laguna.sql
```

Подставьте свой `USER` (часто `root`). Если вход по ключу:

```powershell
scp -i "$env:USERPROFILE\.ssh\id_ed25519" "F:\Проекты MyWave\NEW2026\Spot Map\tmp\prod_gap_secretspot_mywave_laguna.sql" USER@62.113.42.227:/tmp/prod_gap_secretspot_mywave_laguna.sql
```

---

## B. На сервере (bash) — вариант с `DATABASE_URL` в окружении

```bash
set -euo pipefail

# 0) Перейти в каталог проекта SpotMap (поправьте путь, если другой)
cd /opt/spotmap 2>/dev/null || cd /var/www/spotmap 2>/dev/null || cd ~

# 1) Подтянуть DATABASE_URL из .env API (если ещё не в окружении)
if [ -z "${DATABASE_URL:-}" ]; then
  set -a
  # типичные места:
  [ -f services/api/.env ] && . ./services/api/.env
  [ -f .env ] && . ./.env
  set +a
fi
echo "DATABASE_URL is set: $([ -n "${DATABASE_URL:-}" ] && echo yes || echo NO)"
test -n "${DATABASE_URL:-}"

# 2) Backup
STAMP=$(date +%F_%H%M)
pg_dump -Fc "$DATABASE_URL" -f "/tmp/spotmap_backup_${STAMP}.dump"
ls -lh "/tmp/spotmap_backup_${STAMP}.dump"

# 3) Проверить SQL-файл
test -f /tmp/prod_gap_secretspot_mywave_laguna.sql
sha256sum /tmp/prod_gap_secretspot_mywave_laguna.sql
# ожидаемо: C97161AA00EA8DE4206F6266C82DD880E2310856A9520BF1C9EE683CAA18D0E6

# 4) Применить gapfill
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f /tmp/prod_gap_secretspot_mywave_laguna.sql

# 5) Поправить уже существующие прод-имена НН
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 <<'SQL'
UPDATE staging_candidates
SET raw_disciplines = 'CABLE_CIRCUIT;CABLE_REVERSE;кольцо;реверс',
    candidate_kind = 'cable_installation',
    updated_at = now()
WHERE lower(raw_name) LIKE '%enso%';

UPDATE staging_candidates
SET raw_disciplines = 'CABLE_REVERSE;реверс',
    candidate_kind = 'cable_installation',
    updated_at = now()
WHERE lower(raw_name) LIKE '%wake52%';
SQL

# 6) Быстрая проверка в БД
psql "$DATABASE_URL" -c "
SELECT display_name, publication_status, geo_status,
       ST_Y(point::geometry) AS lat, ST_X(point::geometry) AS lng
FROM spots
WHERE display_name ILIKE '%secret%'
   OR display_name ILIKE '%mywave%'
   OR display_name ILIKE '%лагуна%'
   OR display_name ILIKE '%enso%'
   OR display_name ILIKE '%wake52%'
ORDER BY display_name;
"
```

---

## C. Если Postgres в Docker

Сначала найдите контейнер:

```bash
docker ps --format '{{.Names}}\t{{.Image}}' | grep -Ei 'postgres|postgis|spotmap'
```

Пример (имя контейнера замените на своё):

```bash
set -euo pipefail
STAMP=$(date +%F_%H%M)
DB_CONTAINER=spotmap-postgis   # <-- ваше имя
DB_USER=spotmap
DB_NAME=spotmap

docker exec -t "$DB_CONTAINER" pg_dump -U "$DB_USER" -Fc "$DB_NAME" > "/tmp/spotmap_backup_${STAMP}.dump"
docker cp /tmp/prod_gap_secretspot_mywave_laguna.sql "$DB_CONTAINER":/tmp/prod_gap_secretspot_mywave_laguna.sql
docker exec -i "$DB_CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 -f /tmp/prod_gap_secretspot_mywave_laguna.sql

docker exec -i "$DB_CONTAINER" psql -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 <<'SQL'
UPDATE staging_candidates
SET raw_disciplines = 'CABLE_CIRCUIT;CABLE_REVERSE;кольцо;реверс',
    candidate_kind = 'cable_installation',
    updated_at = now()
WHERE lower(raw_name) LIKE '%enso%';

UPDATE staging_candidates
SET raw_disciplines = 'CABLE_REVERSE;реверс',
    candidate_kind = 'cable_installation',
    updated_at = now()
WHERE lower(raw_name) LIKE '%wake52%';
SQL
```

---

## D. Код API (чтобы SecretSpot не рисовался как «реверс»)

Нужен актуальный `services/api/app/disciplines.py` (boat-primary для гибридов).

Если деплой через git в каталоге проекта:

```bash
cd /opt/spotmap   # или ваш путь
git status
git fetch origin
# если правки уже в вашей ветке/коммите — подтяните её; иначе скопируйте disciplines.py вручную
# git pull

# restart — один из вариантов, что реально стоит на сервере:
systemctl restart spotmap-api || true
systemctl restart spotmap || true
docker compose restart api || true
docker compose -f /opt/spotmap/infra/docker-compose.yml restart || true
```

Без обновления `disciplines.py` пины появятся, но SecretSpot/Take&Wake могут снова показать иконку реверса.

---

## E. Проверка с любой машины

```bash
curl -s 'https://map.mywavewake.ru/v1/map/points?limit=2000' \
| python3 -c "
import sys, json
d = json.load(sys.stdin)
rows = [(f['properties']['name'], f['properties'].get('primary_discipline'), f['properties'].get('disciplines')) for f in d['features']]
for name, primary, discs in rows:
    low = name.lower()
    if any(x in low for x in ('secret', 'mywave', 'лагуна', 'enso', 'wake52')):
        print(name, '|', primary, '|', discs)
print('total', len(rows))
"
```

Ожидаемо увидеть:
- `SecretSpot (WakeDivision)` — primary из boat/surf семьи, в disciplines есть wakesurf + wakeboard_boat (+ reverse)
- `MyWave Wake`
- `Вейкпарк Лагуна (Хабаровск)` — cable_reverse
- ENSO/WAKE52 — cable_ring / cable_reverse, без boat-семьи

---

## Rollback

```bash
# bare / DATABASE_URL
pg_restore -c -d "$DATABASE_URL" /tmp/spotmap_backup_YYYY-MM-DD_HHMM.dump

# docker
docker exec -i spotmap-postgis pg_restore -U spotmap -d spotmap -c < /tmp/spotmap_backup_YYYY-MM-DD_HHMM.dump
```
