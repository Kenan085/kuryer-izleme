# Kuryer İzləmə

Kuryer çatdırılmalarının izlənməsi sistemi. Dispetçer sifariş yaradır və kuryer təyin edir,
kuryer statusları dəyişir (götürdü → yolda → çatdırdı), müştəri izləmə kodu ilə bağlamasının
harada olduğunu görür.

**Çətin hissə:** status maşını. Yalnız icazəli keçidlər mümkündür: çatdırılmış sifariş yenidən
"yolda" ola bilməz. İki sorğu eyni anda statusu dəyişməyə çalışsa, yalnız biri keçir
(bax: [ADR-0003](docs/adr/0003-status-machine.md)).

## Bir komanda ilə işə salmaq

Tələb olunan: Docker və Docker Compose.

```bash
docker compose up --build
```

| Ünvan | Nə var |
|---|---|
| http://localhost:8000/ | Ana səhifə: rol seçimi |
| http://localhost:8000/dispetcer | Dispetçer paneli: sifariş, kuryer, təyinat, ləğv, qaytarma |
| http://localhost:8000/kuryer | Kuryer səhifəsi: yalnız öz sifarişləri və kuryer düymələri |
| http://localhost:8000/izle | Müştəri izləmə səhifəsi (izləmə kodu ilə) |
| http://localhost:8000/docs | API sənədləri (Swagger) |
| http://localhost:8000/health | Sağlamlıq yoxlaması |

Miqrasiyalar konteyner qalxanda avtomatik işləyir.

### 1 dəqiqəlik demo

1. Dispetçer panelində (`/dispetcer`) kuryer əlavə et, sonra sifariş yarat və kuryer təyin et.
2. Kuryer səhifəsində (`/kuryer`) həmin kuryeri seç → "Götürdüm" → "Yola çıxdım" → "Çatdırdım".
3. Dispetçer panelində sifarişin koduna klikləyib izləmə səhifəsində zaman xəttini göstər.
4. Swagger-də (`/docs`) çatdırılmış sifarişi yenidən `in_transit` etməyə çalış: **409 invalid_transition**.

## Testləri işə salmaq

Testlər real PostgreSQL tələb edir.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
docker compose up -d db          # yalnız bazanı qaldırır (kuryer_test bazası avtomatik yaranır)
pytest --cov=app                 # bütün testlər + örtük
pytest tests/unit                # yalnız status maşınının unit testləri (baza lazım deyil)
```

Test bazası `TEST_DATABASE_URL` ilə dəyişdirilə bilər (default:
`postgresql+psycopg://app:app@localhost:5432/kuryer_test`).

## Kod keyfiyyəti

```bash
pre-commit install               # bir dəfə: hər commit-dən əvvəl ruff işləyəcək
pre-commit run --all-files       # əl ilə yoxlama
```

## Struktur

```
app/
  couriers/   kuryerlər, aktivlik                       (açıq interfeys: __init__.py)
  orders/     sifarişlər, izləmə kodu, şərtli UPDATE     (açıq interfeys: __init__.py)
  tracking/   status maşını, təyinat, tarixçə            (açıq interfeys: __init__.py)
    transitions.py   <- ÇƏTİN HİSSƏ: icazəli keçidlər cədvəli
  web/        ana səhifə, dispetçer, kuryer və izləmə səhifələri (HTML + JS)
    static/   səhifələrin ortaq CSS və JS faylları
  main.py     FastAPI tətbiqi, /health, log middleware, xəta handler
migrations/   Alembic miqrasiyaları
tests/unit/         status maşınının bazasız testləri (bütün 64 keçid cütü)
tests/integration/  API və paralel sorğu testləri (real PostgreSQL)
docs/         tələblər, ADR-lər, C4 diaqramları, iş prosesi
```

## Konfiqurasiya

| Dəyişən | Default | Mənası |
|---|---|---|
| `DATABASE_URL` | `postgresql+psycopg://app:app@localhost:5432/kuryer` | Baza ünvanı |
| `MAX_ACTIVE_ORDERS_PER_COURIER` | `3` | Kuryerin eyni anda ən çox aktiv sifarişi |
| `MAX_DELIVERY_ATTEMPTS` | `3` | Ən çox çatdırılma cəhdi |
| `LOG_LEVEL` | `INFO` | Log səviyyəsi |
| `APP_VERSION` | `1.0.0` | Tətbiqin versiyası: `/health` cavabında və `/docs`-da görünür |

## Sənədlər

- [Tələblər, user story-lər və Given–When–Then](docs/requirements.md)
- [ADR-0001: Modul monolit](docs/adr/0001-modular-monolith.md)
- [ADR-0002: Texnologiya seçimi](docs/adr/0002-technology-stack.md)
- [ADR-0003: Status maşını və paralel sorğular](docs/adr/0003-status-machine.md)
- [C4 diaqramları](docs/c4.md)
- [İş prosesi: branch, PR, CI](docs/contributing.md)
