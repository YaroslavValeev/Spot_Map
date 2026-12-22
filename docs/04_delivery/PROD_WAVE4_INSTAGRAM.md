# WAVE4 — Instagram gaps + Татарстан — 2026-11-24

| Файл | SHA256 |
|---|---|
| `tmp/prod_wave4_instagram_gaps.sql` | *(после записи — см. команды)* |

## Решения по Instagram

| IG | Вердикт |
|---|---|
| `@privatewave.club` | **публикуем** Private Wave, Казань |
| `@wake_nn` | **публикуем** Wake NN, Н.Новгород |
| `@icewakepark` | **публикуем** Ice Wake Park @ Ice New, Приамурский (ЕАО); `operation_status=unknown` (лебёдка историческая, на сайте 2026 явно не рекламируется) |
| `@onewave.wakesurf` | уже на карте (Брянск) |
| `@wakekhv` | **не пиним** — коммьюнити/аренда; установка = Laguna (+ Ice) |

Дополнительно (Татарстан gap):
- **Добрый ветер / GoodWind** (Челны) — publish
- **Wake Almet** — fix GPS Ленина → Булгар 12 + cable

## GPS

| Спот | lat, lng | Источник |
|---|---|---|
| Private Wave | 55.799718, 48.977201 | UrbanPlaces / 2GIS |
| Wake NN | 56.329765, 44.055031 | UrbanPlaces + wakenn.ru |
| Добрый ветер | 55.745795, 52.366577 | 2GIS map center |
| Ice Wake Park | 48.53699, 134.89807 | пляж Ice New / Ays Plyazh on site |
| Wake Almet | 54.89063, 52.28059 | OSM/2GIS Булгар 12 |

## Команды

### Windows
```powershell
scp -i "$env:USERPROFILE\.ssh\id_ed25519" "F:\Проекты MyWave\NEW2026\Spot Map\tmp\prod_wave4_instagram_gaps.sql" root@62.113.42.227:/tmp/
```

### Сервер
```bash
set -euo pipefail
STAMP=$(date +%F_%H%M)
DB_CONTAINER=spotmap-postgis
F=/tmp/prod_wave4_instagram_gaps.sql

test -f "$F"
sha256sum "$F"

docker exec -t "$DB_CONTAINER" pg_dump -U spotmap -Fc spotmap > "/tmp/spotmap_backup_wave4_${STAMP}.dump"
docker cp "$F" "$DB_CONTAINER":"$F"
docker exec -i "$DB_CONTAINER" psql -U spotmap -d spotmap -v ON_ERROR_STOP=1 -f "$F"

docker exec -i spotmap-postgis psql -U spotmap -d spotmap -c "
SELECT display_name,
       round(ST_Y(point::geometry)::numeric, 6) lat,
       round(ST_X(point::geometry)::numeric, 6) lng
FROM spots
WHERE display_name IN (
  'Private Wave','Wake NN','Добрый ветер / GoodWind','Ice Wake Park','Wake Almet'
)
ORDER BY display_name;
"

python3 - <<'PY'
import json, urllib.request
checks = [
  ('kazan', '48.95,55.79,49.00,55.81'),
  ('nn', '44.04,56.32,44.07,56.34'),
  ('chelny', '52.35,55.73,52.38,55.76'),
  ('almet', '52.27,54.88,52.29,54.90'),
  ('ice', '134.88,48.52,134.92,48.55'),
]
for label, bbox in checks:
    d = json.load(urllib.request.urlopen(
        f'http://127.0.0.1:18081/v1/map/points?bbox={bbox}&limit=30', timeout=20))
    print('===', label, 'n=', len(d['features']))
    for f in d['features']:
        p = f['properties']
        print(' ', p['name'], f['geometry']['coordinates'], p.get('primary_discipline'))
PY
```

---

# WAVE4B — Красноярск (применено 2026-11-24)

| IG / объект | Вердикт |
|---|---|
| `@wakesurf_krasnoyarsk` | **published** — Wakesurf Красноярск / Extreme Mana, Шумиха 3/3 (`55.92538, 92.27273`) |
| `@wake_club_krasnoyarsk` | **hold** — «in the city», постоянного причала с GPS нет |
| RS Wake Park | **GPS fixed** → Емельяновское `56.160723, 92.594512` |

Файлы на сервере: `/tmp/prod_wave4_instagram_gaps.sql` + `/tmp/prod_wave4b_krasnoyarsk.sql` (оба COMMIT).
