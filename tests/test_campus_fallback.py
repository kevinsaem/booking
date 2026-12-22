"""캠퍼스 페이지 — DB를 못 읽어도 선부·초지 캠퍼스가 보이는지 (2026-12-22, MS-SQL 로그인 거부 대응).
실행: venv/bin/python -m pytest -q tests/test_campus_fallback.py"""
from fastapi.testclient import TestClient

import app.routers.site_pages as sp
from main import app


def test_campus_shows_fallback_when_db_empty(monkeypatch):
    monkeypatch.setattr(sp, "execute_query", lambda *a, **k: [])
    r = TestClient(app).get("/campus")
    assert r.status_code == 200
    for s in ("안산 선부 캠퍼스", "안산 초지 캠퍼스", "선부로 183", "초지로 118", "월~금 14:00-21:00",
              "campus/sunbu_01_entrance.jpg", "campus/choji_class_01.jpg"):
        assert s in r.text, s
    assert "sunbu_10_book_publish" not in r.text
    assert "10:50" not in r.text


def test_campus_hides_unconsented_photo_from_db():
    r = TestClient(app).get("/campus")
    assert r.status_code == 200
    assert "sunbu_10_book_publish" not in r.text
