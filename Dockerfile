FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
# Baza image-dəki sistem paketlərinin təhlükəsizlik yeniləmələri (Trivy üçün)
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*
# Asılılıqlar ayrıca qatda: kod dəyişəndə yenidən yüklənmir
COPY requirements.txt .
# Asılılıqları quraşdırır (yavaş internet üçün uzun timeout), sonra pip-i silir:
# işləyən tətbiqə lazım deyil, öz içində isə köhnə setuptools nüsxəsi daşıyır
# (Trivy: CVE-2025-47273).
RUN pip install --default-timeout=120 --retries 10 -r requirements.txt && \
    pip uninstall -y pip setuptools

COPY alembic.ini .
COPY migrations ./migrations
COPY app ./app
COPY docker/entrypoint.sh /entrypoint.sh

# Tətbiq root olmayan istifadəçi ilə işləyir (təhlükəsizlik)
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health', timeout=2)"

ENTRYPOINT ["sh", "/entrypoint.sh"]
