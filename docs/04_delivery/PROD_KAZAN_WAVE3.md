# WAVE3 — Казань (ProVoda + WakeKazan) — 2026-11-23

После успешного WAVE2 / `moscow_city`.

| Что | Файл | SHA256 |
|---|---|---|
| SQL | `tmp/prod_kazan_wave3.sql` | `9F23F5E7E26F4135F29EBA214E42D0B02D8AA63805379EC0061618DBE9CE3ED8` |

## Что найдено

| Клуб | Было на карте | Решение |
|---|---|---|
| **ProVoda Казань** (Лебяжье) | нет (ошибочно сматчено с *ProVoda Благовещенск*) | добавить pin + cable |
| **WakeKazan** Торфяная 83В | pin был в центре на Кремлёвской (~55.79, 49.11) — это жилой дом | перенести на OSINT GPS |
| **WakeKazan — Куземетьево** Майкопская 1Д | отсутствовал как отдельный спот | добавить boat/wakesurf pin |
| «Ptivet Wake» | отдельного клуба нет | трактуем как WakeKazan |

## GPS (OSINT)

| Объект | lat, lng | Адрес | Источник |
|---|---|---|---|
| WakeKazan (Торфяная) | `55.835573, 49.187657` | Торфяная 83В | 2GIS / UrbanPlaces |
| WakeKazan — Куземетьево | `55.810271, 48.857185` | Майкопская 1Д | Nominatim + wakekazan.ru |
| ProVoda Казань | `55.834153, 48.961566` | Озеро Лебяжье 2/2 | UrbanPlaces / 2GIS |

`ProVoda Благовещенск` не трогаем.

## moscow_city (проверка после деплоя)

Публичный `?region=moscow_city` → **61** пин (включая «Акватория Wake Division — Крокус»). Серверное `msk 9` было переходным (два uvicorn / обрезанный python).

---

# Команды

## A. Windows → сервер

```powershell
scp -i "$env:USERPROFILE\.ssh\id_ed25519" "F:\Проекты MyWave\NEW2026\Spot Map\tmp\prod_kazan_wave3.sql" root@62.113.42.227:/tmp/
```

## B. Сервер — SQL

```bash
set -euo pipefail
STAMP=$(date +%F_%H%M)
DB_CONTAINER=spotmap-postgis

test -f /tmp/prod_kazan_wave3.sql
sha256sum /tmp/prod_kazan_wave3.sql

docker exec -t "$DB_CONTAINER" pg_dump -U spotmap -Fc spotmap > "/tmp/spotmap_backup_wave3_${STAMP}.dump"
ls -lh "/tmp/spotmap_backup_wave3_${STAMP}.dump"

docker cp /tmp/prod_kazan_wave3.sql "$DB_CONTAINER":/tmp/prod_kazan_wave3.sql
docker exec -i "$DB_CONTAINER" psql -U spotmap -d spotmap -v ON_ERROR_STOP=1 -f /tmp/prod_kazan_wave3.sql
```

## C. Проверка

```bash
docker exec -i spotmap-postgis psql -U spotmap -d spotmap -c "
SELECT display_name,
       round(ST_Y(point::geometry)::numeric, 6) lat,
       round(ST_X(point::geometry)::numeric, 6) lng
FROM spots
WHERE display_name IN ('WakeKazan','WakeKazan — Куземетьево','ProVoda Казань','ProVoda Благовещенск')
ORDER BY display_name;
"

python3 - <<'PY'
import json, urllib.request
bbox='48.85,55.80,49.20,55.85'
d=json.load(urllib.request.urlopen(f'http://127.0.0.1:18081/v1/map/points?bbox={bbox}&limit=50', timeout=20))
for f in d['features']:
    p=f['properties']; print(p['name'], f['geometry']['coordinates'], p.get('primary_discipline'))
print('n=', len(d['features']))
PY
```

Ожидаемо ≥3 пина в Казани: WakeKazan (Торфяная), Куземетьево, ProVoda Казань.
