"""Bütün testlər üçün ortaq ayar.

Testlər HEÇ VAXT əsas bazaya yazmır: DATABASE_URL test bazasına yönləndirilir.
Bu sətir app import olunmazdan ƏVVƏL işləməlidir, ona görə faylın başındadır.
"""

import os

os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL", "postgresql+psycopg://app:app@localhost:5432/kuryer_test"
)
