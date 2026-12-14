# İş prosesi

## Qaydalar

1. `main` budağına birbaşa push qadağandır. Hər dəyişiklik ayrıca budaqda edilir və PR ilə gəlir.
2. PR birləşdirilməzdən əvvəl: **1 təsdiq** (başqa komanda üzvündən) və **yaşıl CI**.
3. PR kiçik olmalıdır: bir user story və ya bir qayda. AI yazan kod da kiçik PR-lara bölünür.
4. PR şablonundakı bütün bölmələr doldurulur, xüsusilə "Hansı hissəni AI yazıb?".
5. AI yeni paket əlavə edibsə: paketin PyPI-da həqiqətən mövcud olduğu və lisenziyası yoxlanır.
6. Çətin hissənin (R1–R7) testlərini komanda özü yazır və ya sətir-sətir yoxlayır.

## Gündəlik axın

```bash
git checkout main && git pull
git checkout -b feature/us-7-cancel-rules      # budaq adı: feature/..., fix/..., docs/...
# ... dəyişiklik + test ...
pytest
git add . && git commit -m "Ləğv üçün başlama vaxtı qaydası"   # pre-commit avtomatik işləyir
git push -u origin feature/us-7-cancel-rules
# GitHub-da PR aç -> şablonu doldur -> bir üzvdən review istə
```

## Repozitoriyanın bir dəfəlik ayarı (GitHub)

1. **Settings → Collaborators**: komandanın bütün üzvləri və müəllim əlavə olunur.
2. **Settings → Branches → Add branch ruleset** (və ya *Branch protection rule*), hədəf `main`:
   - *Require a pull request before merging* → *Required approvals: 1*
   - *Require status checks to pass* → `Lint (ruff)`, `Testlər + örtük`, `Semgrep (SAST)`,
     `Docker build + Trivy + smoke test`
   - *Block force pushes*
3. **Actions** bölməsində workflow-un işə düşdüyünü yoxlayın.

## CI pipeline (`.github/workflows/ci.yml`)

```
lint ──► test (+ örtük hesabatı) ──┐
                                   ├──► build (docker build → Trivy → compose up → /health)
semgrep ───────────────────────────┘
```
