# ADR-0002: Texnologiya seçimi

- Status: Qəbul edilib
- Tarix: 2026-12-14

## Kontekst

Dil və framework sərbəstdir (Python, Java, C#, JS/TS). Seçim aşağıdakılara görə edilir:
komandanın bilikləri, qısa müddət, paralel sorğuların etibarlı idarəsi və testlərin sadəliyi.

## Qərar

| Sahə | Seçim | Səbəb |
|---|---|---|
| Dil | Python 3.12 | Komandanın hamısı bilir, kod qısa və oxunaqlıdır |
| Web framework | FastAPI | Pydantic ilə avtomatik validasiya (yanlış status adı avtomatik 422), `/docs`-da hazır Swagger |
| ORM | SQLAlchemy 2.0 | Şərtli `UPDATE ... WHERE` və `SELECT ... FOR UPDATE` üzərində tam nəzarət |
| Miqrasiya | Alembic | Sxem dəyişiklikləri versiyalanır, konteyner qalxanda avtomatik tətbiq olunur |
| Baza | PostgreSQL 16 | Sətir səviyyəsində kilidlər, `CHECK` məhdudiyyətləri, etibarlı tranzaksiyalar |
| Testlər | pytest, pytest-cov, FastAPI TestClient | Parametrli testlərlə bütün keçid matrisini yoxlamaq asandır |
| Lint/format | ruff (+ pre-commit) | Bir alət həm linter, həm formatlayıcı |
| Loglar | structlog | JSON loglar, `request_id` konteksti |
| UI | Sadə HTML + JavaScript (framework yoxdur) | Build mərhələsi yoxdur, FastAPI özü verir |
| Konteyner / CI | Docker compose, GitHub Actions | Tətbiq + baza bir komanda ilə; lint, test, örtük, build, Semgrep, Trivy |

## Alternativlər

- **Django + DRF.** Admin paneli hazırdır, amma çoxlu "sehrli" davranış müdafiədə izahı
  çətinləşdirir.
- **SQLite.** Quraşdırma tələb etmir, amma sətir kilidi (`FOR UPDATE`) yoxdur və bütün
  bazanı kilidləyir; paralel sorğu testləri realist olmur.
- **Hazır state machine kitabxanası** (`transitions`, `python-statemachine`). Rədd edildi:
  bizim maşın bir lüğət və bir funksiyadır (~40 sətir); kitabxana əlavə asılılıq və öyrənmə
  tələb edir, müdafiədə "bu kitabxana daxildə nə edir?" sualına cavab vermək çətinləşir.

## Nəticələr

- İnteqrasiya testləri real PostgreSQL tələb edir (lokalda `docker compose up -d db`,
  CI-da `services: postgres`).
