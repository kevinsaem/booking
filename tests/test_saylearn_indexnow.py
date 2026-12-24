"""/saylearn 이동 · IndexNow 키 파일 · 메인 '더 보기' 학원 채널 — 2026-12-24.
실행: venv/bin/python -m pytest --noconftest tests/test_saylearn_indexnow.py
로컬 서버가 떠 있어야 함: venv/bin/python -m uvicorn main:app --port 8591  (BASE 환경변수로 주소 변경 가능)"""
from __future__ import annotations

import os

import httpx
import pytest

BASE = os.getenv("BASE", "http://127.0.0.1:8591")
KEY = "f2c4bb8354114fa69d8ce745f0630453"
SAYLEARN = "https://game.kevinsaem.com/saylearn.html"


@pytest.mark.parametrize("path,expect", [
    ("/saylearn", SAYLEARN),
    ("/saylearn/", SAYLEARN),
    ("/saylearn?from=card", SAYLEARN + "?from=card"),
])
def test_saylearn_redirect(path: str, expect: str) -> None:
    r = httpx.get(BASE + path, follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["location"] == expect


def test_indexnow_key_file() -> None:
    r = httpx.get(f"{BASE}/{KEY}.txt")
    assert r.status_code == 200 and r.text.strip() == KEY
    assert r.headers["content-type"].startswith("text/plain")
    assert httpx.head(f"{BASE}/{KEY}.txt").status_code == 200


def test_more_button_goes_to_academy_channel() -> None:
    html = httpx.get(BASE + "/").text
    assert 'href="https://www.youtube.com/@kevinslab" target="_blank" rel="noopener" class="btn btn-youth' in html
    assert "케빈샘 유튜브에서 더 보기" in html


def test_bing_auth_still_works() -> None:
    assert httpx.get(BASE + "/BingSiteAuth.xml").status_code == 200
