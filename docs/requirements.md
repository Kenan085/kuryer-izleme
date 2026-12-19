# Tələblər

## Rollar

| Rol | Nə edir |
|---|---|
| Dispetçer | Sifariş yaradır, kuryer təyin edir, ləğv edir, qaytarmanı təsdiqləyir |
| Kuryer | Götürdü, yola çıxdı, çatdırdı, çatdıra bilmədi statuslarını qeyd edir |
| Müştəri | İzləmə kodu ilə bağlamanın statusuna baxır |

Sadələşdirmə: autentifikasiya əhatəyə daxil deyil. Sorğuda `courier_id` varsa dəyişikliyi
kuryer, yoxdursa dispetçer edir (bax ADR-0001).

## Status maşını

```mermaid
flowchart LR
    start((başla)) --> created
    created -- "dispetçer təyin edir" --> assigned
    created -- "dispetçer" --> cancelled
    assigned -- "kuryer" --> picked_up
    assigned -- "dispetçer" --> cancelled
    picked_up -- "kuryer" --> in_transit
    in_transit -- "kuryer" --> delivered
    in_transit -- "kuryer" --> failed
    in_transit -- "kuryer" --> on_hold
    on_hold -- "kuryer: davam" --> in_transit
    failed -- "kuryer: təkrar cəhd, ən çox 3" --> in_transit
    failed -- "dispetçer" --> returned

    classDef final fill:#dcfce7,stroke:#16a34a,color:#166534
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#991b1b
    class delivered final
    class returned,cancelled bad
```

Kodda: `app/tracking/transitions.py`, `TRANSITIONS` lüğəti.

## User story-lər

### US-1. Kuryer qeydiyyatı
**Dispetçer kimi**, kuryerləri sistemə əlavə etmək istəyirəm ki, onlara sifariş təyin edə bilim.
- `POST /couriers` ad və telefonla kuryer yaradır (201), yeni kuryer aktivdir.
- Telefon unikaldır (təkrar → 409), formatı yanlışdırsa 422.

### US-2. Kuryeri deaktiv etmək
**Dispetçer kimi**, məzuniyyətdə olan kuryeri deaktiv etmək istəyirəm ki, ona sifariş düşməsin.
- `PATCH /couriers/{id}` `{"is_active": false}` → 200.
- Deaktiv kuryerə təyinat 422 qaytarır (R4).

### US-3. Sifariş yaratmaq
**Dispetçer kimi**, yeni sifariş yaratmaq istəyirəm ki, onu çatdırmağa başlayaq.
- `POST /orders` göndərən, alıcı, telefon və ünvanla sifariş yaradır (201).
- Sifarişə avtomatik unikal izləmə kodu verilir (`KZ-` + 8 simvol), status `created`.

### US-4. Kuryer təyin etmək
**Dispetçer kimi**, sifarişə kuryer təyin etmək istəyirəm ki, o, bağlamanı götürsün.
- `POST /orders/{id}/assign` `{"courier_id": 1}` → 200, status `assigned`.
- Yalnız `created` statusunda olan sifarişə təyinat olur.
- Kuryer aktiv olmalıdır, 3-dən çox aktiv sifarişi ola bilməz (R4).

### US-5. Kuryerin status dəyişməsi (çətin hissə)
**Kuryer kimi**, sifarişin vəziyyətini qeyd etmək istəyirəm ki, dispetçer və müştəri bilsin.
- `POST /orders/{id}/status` `{"status": "picked_up", "courier_id": 1}` → 200.
- Qaydalar R1–R7 ödənməlidir.
- Veb səhifə: `/kuryer`. Kuryer yalnız özünə təyin olunmuş sifarişləri və yalnız kuryer keçidlərini görür.

### US-6. Ləğv və qaytarma
**Dispetçer kimi**, sifarişi ləğv etmək və ya uğursuz sifarişin qaytarılmasını təsdiqləmək istəyirəm.
- Ləğv yalnız `created` və `assigned`-dən mümkündür; bağlama götürüləndən sonra yox.
- `failed` → `returned` yalnız dispetçer tərəfindən.
- Ləğv üçün səbəb (`note`) məcburidir: yoxdursa və ya yalnız boşluqdursa 422; səbəb tarixçədə saxlanır.

### US-7. Müştəri izləməsi
**Müştəri kimi**, izləmə kodu ilə bağlamamın harada olduğunu görmək istəyirəm.
- `GET /track/{kod}` status və zaman xəttini qaytarır; kod böyük/kiçik hərfdən asılı deyil.
- Alıcının telefonu kimi şəxsi məlumatlar göstərilmir. Yanlış kod → 404.
- Veb səhifə: `/izle`.

### US-8. Status tarixçəsi
**Dispetçer kimi**, sifarişin bütün status dəyişikliklərini görmək istəyirəm ki, problemi araşdırım.
- `GET /orders/{id}/history`: hər keçid üçün nədən, nəyə, kim, nə vaxt.

### US-9. Sistemin sağlamlığı
**Administrator kimi**, tətbiqin və bazanın işlədiyini yoxlamaq istəyirəm.
- `GET /health` → 200 `{"status":"ok","database":"ok"}`; baza yoxdursa 503.
- Hər sorğu üçün JSON log: `request_id`, metod, yol, status, müddət.

## Çətin hissənin qaydaları (Given–When–Then)

Testlər: `tests/unit/test_transitions.py` və `tests/integration/test_status_machine.py`
(`test_r1_...` – `test_r7_...`).

**R1. Yalnız icazəli keçidlər**
- Given sifariş `delivered` statusundadır
- When kuryer statusu `in_transit` etməyə çalışır
- Then cavab 409 `invalid_transition` olur, status dəyişmir
- (Unit testdə cədvəldə olmayan bütün 55 cüt yoxlanılır.)

**R2. Son statuslar dəyişmir**
- Given sifariş `delivered`, `returned` və ya `cancelled` statusundadır
- When istənilən statusa keçid istənilir
- Then cavab 409 olur

**R3. Keçidi yalnız düzgün iştirakçı edir**
- Given sifariş 1 nömrəli kuryerə təyin olunub (`assigned`)
- When 2 nömrəli kuryer və ya dispetçer `picked_up` göndərir
- Then cavab 403 olur

**R4. Kuryerin limiti və aktivliyi**
- Given kuryerin 3 aktiv sifarişi var (və ya kuryer deaktivdir)
- When ona yeni sifariş təyin edilir
- Then cavab 422 olur
- And eyni kuryerə 10 təyinat eyni anda gəlsə, dəqiq 3-ü keçir

**R5. Ən çox 3 çatdırılma cəhdi**
- Given sifariş 3 dəfə `failed` olub
- When kuryer təkrar `in_transit` göndərir
- Then cavab 422 olur
- And dispetçer `returned` edə bilir (200)

**R6. Hər keçid tarixçəyə yazılır**
- Given sifariş created → assigned → picked_up → in_transit → delivered yolunu keçib
- When tarixçə sorğulanır
- Then 4 sətir var: nədən, nəyə, kim (dispetçer/kuryer), nə vaxt
- And rədd olunan keçid tarixçəyə yazılmır

**R7. Eyni anda gələn keçidlərdən yalnız biri keçir**
- Given sifariş `in_transit` statusundadır
- When 10 sorğu eyni anda gəlir (5-i `delivered`, 5-i `failed`)
- Then dəqiq 1 sorğu uğurlu olur, 9-u 409 alır
- And tarixçədə `in_transit`-dən yalnız 1 keçid var
