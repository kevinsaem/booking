"""홈페이지 작품소개 /works — 2026-12-25.
실행: venv/bin/python -m pytest --noconftest tests/test_works_page.py
로컬 서버(8591)가 떠 있어야 함. 작품 목록 API(게임웹 /api/home-works)는 게임웹 tests/test_home_works.py 에서 시험."""
from __future__ import annotations

import os
import re

import httpx

from app.services import home_works as hw

BASE = os.getenv("BASE", "http://127.0.0.1:8591")


def _it(**kw):
    d = {"title": "T", "description": "", "author": "김○욱", "grade": "초3", "band": "elem",
         "category": "game", "stack": "html", "url": "https://a.example", "thumbnail": "https://game.kevinsaem.com/u.jpg"}
    d.update(kw)
    return d


def test_clean_rejects_unsafe_items() -> None:
    assert hw._clean(_it()) is not None
    assert hw._clean(_it(url="javascript:alert(1)")) is None
    assert hw._clean(_it(url="http://plain.example")) is None
    assert hw._clean(_it(thumbnail="/uploads/x.jpg")) is None
    assert hw._clean(_it(band="adult")) is None
    assert hw._clean(_it(category="other")) is None
    assert hw._clean({"title": "no url"}) is None


def test_summarize_counts_and_grade_range() -> None:
    items = [hw._clean(_it(grade="중3", band="mid", category="web")), hw._clean(_it(grade="초3")),
             hw._clean(_it(grade="고1", band="high")), hw._clean(_it(grade="초10"))]
    s = hw.summarize(items, 3)
    assert s["count"] == 4 and s["students"] == 3
    assert s["grade_range"] == "초3~고1"
    assert s["band_counts"] == {"elem": 2, "mid": 1, "high": 1}
    assert s["cat_counts"]["web"] == 1 and s["cat_counts"]["game"] == 3


def test_works_page_renders() -> None:
    r = httpx.get(BASE + "/works")
    assert r.status_code == 200
    t = r.text
    assert "<title>학생 작품소개 | 초등·중고등 학생이 직접 만든 게임·웹·앱 | 케빈샘AI코딩</title>" in t
    assert '<link rel="canonical" href="https://www.kevinsaem.com/works">' in t
    assert "아이들이 직접 만들어" in t and "우리 아이도 만들 수 있을까요?" in t
    assert 'href="/elementary"' in t and 'href="/youth"' in t and "pf.kakao.com/_xgnxoUj" in t
    if 'class="wk-card"' in t:  # 작품이 있을 때
        assert '"@type":"ItemList"' in t and "가운데 글자를 가렸습니다" in t
        assert not re.search(r'class="wk-card" href="(?!https://)', t)  # 작품 링크는 https 만
    # 메뉴: 작품소개 → /works (새 창 아님)
    assert '<a href="/works">작품소개</a>' in t


def test_old_plaza_address_moves_to_works() -> None:
    r = httpx.get(BASE + "/plaza", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"] == "/works"
