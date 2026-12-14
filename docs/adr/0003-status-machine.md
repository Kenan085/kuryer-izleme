# ADR-0003: Status maşını kodda, paralellik bazada

- Status: Qəbul edilib
- Tarix: 2026-12-14

## Kontekst

Tələb: sifariş statusu yalnız icazəli yollarla dəyişməlidir. Çatdırılmış sifariş yenidən
"yolda" ola bilməz. İki problem var:

1. **Qaydaların özü:** hansı statusdan hansına, kim keçə bilər?
2. **Paralel sorğular:** sifariş `assigned` statusundadır. Dispetçer "ləğv et", eyni saniyədə
   kuryer "götürdüm" basır. Hər iki sorğu bazadan `assigned` oxuyur, hər iki keçid cədvələ görə
   icazəlidir və hər ikisi yazır. Nəticədə status sonuncunun dediyi olur, məsələn `cancelled`,
   amma bağlama artıq kuryerin əlindədir. Tarixçədə isə bir-birinə zidd iki keçid qalır.
   Buna **lost update** (itən yeniləmə) deyilir.

## Qərar

### 1. Qaydalar: bir cədvəl (`app/tracking/transitions.py`)

```python
TRANSITIONS: dict[tuple[S, S], Actor] = {
    (S.CREATED, S.ASSIGNED): Actor.DISPATCHER,
    (S.IN_TRANSIT, S.DELIVERED): Actor.COURIER,
    ...
}
```

`check_transition()` ardıcıl yoxlayır: son statusdurmu (R2) → cədvəldə varmı (R1) → rol
düzgündürmü (R3) → cəhd limiti (R5). Cədvəldə olmayan hər şey qadağandır, yəni "default deny".
Yeni keçid əlavə etmək bir sətir yazmaq deməkdir.

### 2. Paralellik: şərtli UPDATE (`orders.compare_and_set_status`)

```sql
UPDATE orders SET status = :new
WHERE id = :id AND status = :expected   -- oxuduğumuz status hələ də budurmu?
```

İki tranzaksiya eyni sətri dəyişəndə PostgreSQL ikincini birincinin commit-inə qədər
gözlədir. Sonra ikincinin `WHERE status = :expected` şərti artıq ödənmir, 0 sətir dəyişir.
Servis bunu görüb `409 concurrent_update` qaytarır və tarixçəyə heç nə yazmır (R7).
Status və tarixçə yazısı **bir tranzaksiyadadır**.

### 3. Kuryer limiti: sətir kilidi

Təyinat zamanı kuryer sətri `SELECT ... FOR UPDATE` ilə kilidlənir, sonra aktiv sifarişlər
sayılır. Eyni kuryerə eyni anda gələn təyinatlar növbəyə düzülür və hər biri əvvəlkilərin
nəticəsini görür. Limit aşılmır (R4).

## Alternativlər

- **Yoxlamanı yalnız kodda etmək** (oxu → yoxla → yaz). Paralel sorğularda lost update
  verir: R7 testi bunu tutur.
- **Versiya sütunu (optimistic locking, `version = version + 1`).** Eyni dərəcədə düzgündür.
  Bizdə status özü versiya rolunu oynayır və əlavə sütun lazım olmur.
- **Bütün keçidlərdə `SELECT ... FOR UPDATE` (pessimistic locking).** İşləyir, amma hər
  oxumada kilid saxlanır. Şərtli UPDATE daha sadədir.
- **Bazada trigger ilə keçid cədvəli.** Qayda yan keçilə bilməz, amma PL/pgSQL kodunu
  testləmək və izah etmək çətindir; qaydalar iki yerə bölünür.
- **SERIALIZABLE izolyasiya.** İşləyir, amma serialization xətalarında təkrar cəhd məntiqi
  lazımdır.

## Nəticələr

- Bütün qaydalar bir faylda: unit testlər 64 (hazırkı, yeni) cütün hamısını bazasız yoxlayır.
- Paralellik qorunması real PostgreSQL-də 10 thread ilə testlənir.
- Bazada əlavə müdafiə də var: `CHECK` statusun mümkün dəyərlərdən biri olmasını və
  kuryeri olmayan sifarişin yalnız `created`/`cancelled` ola bilməsini təmin edir.
