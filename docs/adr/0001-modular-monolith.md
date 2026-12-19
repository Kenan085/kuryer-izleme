# ADR-0001: Arxitektura: modul monolit

- Status: Qəbul edilib
- Tarix: 2026-12-14

## Kontekst

Layihə 4 nəfərlik komanda tərəfindən qısa müddətdə hazırlanır. Sistem kiçikdir: kuryerlər,
sifarişlər və statuslar. Çətin hissə (status keçidləri və paralel sorğular) bir verilənlər
bazası tranzaksiyası daxilində həll olunmalıdır.

## Qərar

Tətbiq **bir proses, bir baza** olan **modul monolit** kimi qurulur. Üç modul var:

| Modul | Məsuliyyət | Açıq interfeys |
|---|---|---|
| `couriers` | Kuryerlər və aktivlik | `get_courier` |
| `orders` | Sifarişlər, izləmə kodu; `orders` cədvəlinin yeganə sahibi | `get_order`, `get_by_tracking_code`, `count_active_for_courier`, `compare_and_set_status`, `OrderStatus` |
| `tracking` | Status maşını, təyinat, tarixçə | `assign_courier`, `change_status`, `history` |

Qaydalar:
- Hər modulun öz `models`, `schemas`, `service`, `router` faylları var.
- Modul başqa modulun yalnız `__init__.py`-da ixrac olunanlarından istifadə edir.
- `orders` cədvəlinə yalnız `orders` modulu yazır. `tracking` statusu dəyişmək üçün
  `orders.compare_and_set_status(...)` çağırır, birbaşa SQL yazmır.
- Asılılıq bir istiqamətlidir: `tracking` → `orders`, `couriers`. Əksinə asılılıq yoxdur.
- Servislər HTTP-dən xəbərsizdir; `DomainError` atırlar, HTTP-yə çevirmə `main.py`-da olur.
- Autentifikasiya əhatəyə daxil deyil: `courier_id` sorğuda göndərilir.
- Veb interfeys ayrıca layihə deyil: FastAPI hər rol üçün ayrıca statik HTML səhifə verir
  (dispetçer, kuryer, müştəri), hamısı eyni API-ni çağırır. Ortaq CSS/JS `/static`-dədir.

## Alternativlər

- **Mikroservislər** (sifariş servisi, kuryer servisi, izləmə servisi). Rədd edildi: status
  dəyişikliyi ilə tarixçə yazısı bir tranzaksiyada olmalıdır; servislər arasında bu, paylanmış
  tranzaksiya və ya saga tələb edir. Bu ölçüdə sistem üçün fayda yoxdur.
- **Ayrı frontend** (React/Vue). Rədd edildi: ayrıca build, ayrıca konteyner, izah ediləcək
  çoxlu kod. İki səhifə üçün sadə HTML + JavaScript kifayətdir.

## Nəticələr

- Bir `docker compose up` ilə bütün sistem, interfeys də daxil, qalxır.
- Status və tarixçə bir tranzaksiyada yazılır: biri yazılıb, digəri yazılmamış qala bilməz.
