# Финальный выкат WAVE2 — 2026-11-23

Два артефакта:

| Что | Файл | SHA256 |
|---|---|---|
| Данные (GPS + grade B + статус) | `tmp/prod_wave2_fixes.sql` | `53D6501BC0822F2BFDD257768D8D7B4ED08085A9C663AE0AF3089EBD5F6E37A3` |
| Код moscow_city + disciplines | `tmp/prod_deploy_moscow_city.zip` | `13442767162FD76E2884A6F37C5EA1B478BBEEDF41E50B4276619372C990558A` |

## Содержимое SQL

1. **Парус 39 / Wake39** → GPS `54.65234, 20.358917` (Рабочий 7Б)
2. **ЗаАзяково** → `operation_status = temporarily_closed`
3. **Позитив** (Ярославль)
4. **Добрянка Wake Park**
5. **Wake Park Белкино** (Ставрополь)
6. **Volga Wake Park** (Саратов / Хуторок)

Не публиковали без адресного GPS: Озёрный край/Удомля, Камчатка, Байкал, Емельяново, FUNWAKE33, Gasfort/Крым.

## Содержимое ZIP (код)

- `app/regions.py` — `moscow_city`
- `app/main.py` — `?region=`
- `app/disciplines.py` — boat-primary для гибридов
- `app/map_queries.py`
- `app/static/{app.js,embed.html,index.html,styles.css}`

---

# ТОЧНЫЕ КОМАНДЫ

## A. С Windows — залить оба файла

```powershell
scp -i "$env:USERPROFILE\.ssh\id_ed25519" `
  "F:\Проекты MyWave\NEW2026\Spot Map\tmp\prod_wave2_fixes.sql" `
  "F:\Проекты MyWave\NEW2026\Spot Map\tmp\prod_deploy_moscow_city.zip" `
  root@62.113.42.227:/tmp/
```

## B. На сервере — 1) SQL (данные)

```bash
set -euo pipefail
STAMP=$(date +%F_%H%M)
DB_CONTAINER=spotmap-postgis

test -f /tmp/prod_wave2_fixes.sql
sha256sum /tmp/prod_wave2_fixes.sql
# ожидаемо: 53d6501bc0822f2bfdd257768d8d7b4ed08085a9c663ae0af3089ebd5f6e37a3

docker exec -t "$DB_CONTAINER" pg_dump -U spotmap -Fc spotmap > "/tmp/spotmap_backup_wave2_${STAMP}.dump"
ls -lh "/tmp/spotmap_backup_wave2_${STAMP}.dump"

docker cp /tmp/prod_wave2_fixes.sql "$DB_CONTAINER":/tmp/prod_wave2_fixes.sql
docker exec -i "$DB_CONTAINER" psql -U spotmap -d spotmap -v ON_ERROR_STOP=1 -f /tmp/prod_wave2_fixes.sql
```

Проверка данных:

```bash
docker exec -i spotmap-postgis psql -U spotmap -d spotmap -c "
SELECT display_name, ST_Y(point::geometry) lat, ST_X(point::geometry) lng, operation_status
FROM spots
WHERE display_name IN (
  'Парус 39 / Wake39','Позитив','Добрянка Wake Park','Wake Park Белкино',
  'Volga Wake Park','ЗаАзяково Wake Park'
)
ORDER BY display_name;
"
```

## C. На сервере — 2) Код moscow_city

Сначала найдите каталог API и контейнер:

```bash
set -euo pipefail

# где лежит код
ls -d /opt/spotmap /var/www/spotmap /opt/mywave/spotmap 2>/dev/null || true
docker ps --format '{{.Names}}\t{{.Image}}\t{{.Ports}}' | grep -Ei 'spotmap|uvicorn|18080|fastapi' || true

# типичные точки монтирования
find /opt /var/www -maxdepth 4 -type f -name 'main.py' 2>/dev/null | head -20
```

Распаковка и подстановка (подставьте `APP_DIR` из вывода выше; часто `/opt/spotmap/services/api` или `/var/www/spotmap/services/api`):

```bash
set -euo pipefail
APP_DIR=/opt/spotmap/services/api   # <-- поправьте по find

test -f /tmp/prod_deploy_moscow_city.zip
sha256sum /tmp/prod_deploy_moscow_city.zip
# ожидаемо: 13442767162fd76e2884a6f37c5ea1b478bbeedf41e50b4276619372c990558a

mkdir -p /tmp/spotmap_code_wave2
unzip -o /tmp/prod_deploy_moscow_city.zip -d /tmp/spotmap_code_wave2

# бэкап текущих файлов
BK=/tmp/spotmap_code_backup_$(date +%F_%H%M)
mkdir -p "$BK"
cp -a "$APP_DIR/app/main.py" "$APP_DIR/app/disciplines.py" "$APP_DIR/app/map_queries.py" "$BK/" 2>/dev/null || true
cp -a "$APP_DIR/app/static/app.js" "$APP_DIR/app/static/embed.html" "$APP_DIR/app/static/index.html" "$APP_DIR/app/static/styles.css" "$BK/" 2>/dev/null || true
ls -la "$BK"

# выкат
cp -a /tmp/spotmap_code_wave2/app/regions.py "$APP_DIR/app/regions.py"
cp -a /tmp/spotmap_code_wave2/app/main.py "$APP_DIR/app/main.py"
cp -a /tmp/spotmap_code_wave2/app/disciplines.py "$APP_DIR/app/disciplines.py"
cp -a /tmp/spotmap_code_wave2/app/map_queries.py "$APP_DIR/app/map_queries.py"
cp -a /tmp/spotmap_code_wave2/app/static/app.js "$APP_DIR/app/static/app.js"
cp -a /tmp/spotmap_code_wave2/app/static/embed.html "$APP_DIR/app/static/embed.html"
cp -a /tmp/spotmap_code_wave2/app/static/index.html "$APP_DIR/app/static/index.html"
cp -a /tmp/spotmap_code_wave2/app/static/styles.css "$APP_DIR/app/static/styles.css"

# рестарт API — один из вариантов, что реально есть:
systemctl restart spotmap-api 2>/dev/null || true
systemctl restart spotmap 2>/dev/null || true
API_CTR=$(docker ps --format '{{.Names}}' | grep -Ei 'spotmap.*api|api.*spotmap|uvicorn' | head -1 || true)
if [ -n "${API_CTR:-}" ]; then docker restart "$API_CTR"; fi
if [ -f /opt/spotmap/infra/docker-compose.yml ]; then
  docker compose -f /opt/spotmap/infra/docker-compose.yml restart || true
fi
```

Если код внутри Docker-образа без bind-mount — скопируйте в контейнер:

```bash
API_CTR=$(docker ps --format '{{.Names}}' | grep -Ei 'spotmap|api' | head -1)
echo "API_CTR=$API_CTR"
docker cp /tmp/spotmap_code_wave2/app/. "$API_CTR":/app/app/
docker restart "$API_CTR"
```

## D. Проверки после выката

```bash
# health
curl -s https://map.mywavewake.ru/health

# moscow_city регион в API
curl -s 'https://map.mywavewake.ru/v1/map/points?region=moscow_city&limit=200' \
| python3 -c "import sys,json; d=json.load(sys.stdin); print('count',len(d.get('features',[]))); print([f['properties']['name'] for f in d['features']][:20])"

# Парус GPS
curl -s 'https://map.mywavewake.ru/v1/map/points?bbox=19.5,54.4,22,55.2&limit=50' \
| python3 -c "import sys,json; d=json.load(sys.stdin); 
for f in d['features']:
 p=f['properties'];
 if 'Парус' in p['name'] or 'South' in p['name'] or 'Ростов' in p['name'] or 'Тортуга' in p['name']:
  print(p['name'], f['geometry']['coordinates'], p.get('primary_discipline'))"

# grade B
curl -s 'https://map.mywavewake.ru/v1/map/points?bbox=39.8,57.5,40.0,57.7&limit=20' \
| python3 -c "import sys,json; d=json.load(sys.stdin); print([f['properties']['name'] for f in d['features']])"
```

Ожидаемо:

- `region=moscow_city` отдаёт пины Москвы + Крокус/Мякинино
- Парус ≈ `[20.358917, 54.65234]`
- Позитив в bbox Ярославля

## E. Embed для mywavewake.ru

```html
<iframe
  src="https://map.mywavewake.ru/embed?host=fvls&region=moscow_city"
  title="SpotMap — Москва"
  loading="lazy"
  style="width:100%;height:640px;border:0;border-radius:12px;"
  allow="geolocation"
  referrerpolicy="strict-origin-when-cross-origin"
></iframe>
```

## Rollback

```bash
# данные
docker exec -i spotmap-postgis pg_restore -U spotmap -d spotmap -c < /tmp/spotmap_backup_wave2_YYYY-MM-DD_HHMM.dump

# код — из /tmp/spotmap_code_backup_* обратно в APP_DIR, затем restart
```
