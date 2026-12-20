"""Parametrlərin mühit dəyişənlərindən oxunması (baza lazım deyil)."""

from app.config import load_settings


def test_app_version_default(monkeypatch):
    monkeypatch.delenv("APP_VERSION", raising=False)
    assert load_settings().app_version == "1.0.0"


def test_app_version_from_env(monkeypatch):
    monkeypatch.setenv("APP_VERSION", "2.3.1")
    assert load_settings().app_version == "2.3.1"
