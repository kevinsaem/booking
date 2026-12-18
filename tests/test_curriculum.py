"""커리큘럼 페이지(/curriculum, /curriculum/{slug}) — 2026-12-18.
실행: venv/bin/python -m pytest --noconftest tests/test_curriculum.py
로컬 서버가 떠 있어야 함: venv/bin/python -m uvicorn main:app --port 8591  (BASE 환경변수로 주소 변경 가능)"""
from __future__ import annotations

import json
import os
import re
from html.parser import HTMLParser

import httpx
import pytest

from app.services import curriculum as cu

BASE = os.getenv("BASE", "http://127.0.0.1:8591")
FORBIDDEN = [r"국비", r"내일배움", r"자격증", r"ITQ", r"국영수", r"\d[\d,]*\s*원\b", r"\d+\s*만\s*원"]


class _P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.imgs, self.ld, self._in_ld, self.h1 = [], [], [], False, 0

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "img" and a.get("src"):
            self.imgs.append(a["src"])
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in_ld = True
            self.ld.append("")
        if tag == "h1":
            self.h1 += 1

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_ld = False

    def handle_data(self, d):
        if self._in_ld:
            self.ld[-1] += d


@pytest.fixture(scope="module")
def client():
    with httpx.Client(base_url=BASE, timeout=20) as c:
        try:
            c.get("/")
        except httpx.ConnectError:
            pytest.skip("로컬 서버 없음")
        yield c


def _visible(html: str) -> str:
    """커리큘럼 본문만(공통 메뉴·푸터의 '성인1:1AI활용' 등 제외)."""
    i, j = html.find('<section class="cu-hero'), html.find('<section class="cu-cta')
    html = html[i:j] if i >= 0 and j > i else html
    html = re.sub(r"<script.*?</script>|<style.*?</style>", " ", html, flags=re.S)
    return re.sub(r"<[^>]+>", " ", html)


def test_data_shape():
    assert len(cu.SLUGS) == 53 and len(cu.CATS) == 9
    for s in cu.BY_SLUG.values():
        assert s["answer"].startswith("케빈샘AI코딩학원(안산 선부동·초지동)"), s["slug"]
        assert len(s["steps"]) == 3 and s["faq"] and s["learn"] and s["where"]
        assert all(r in cu.BY_SLUG and r != s["slug"] for r in s["rel"]), s["slug"]
    assert {"ITQ", "SW코딩자격"}.isdisjoint({b.split("_")[0] for s in cu.BY_SLUG.values() for b in s["books"]})
    assert len(cu.POPULAR) == 10 and cu.POPULAR <= set(cu.SLUGS)


@pytest.mark.parametrize("word,a,b,expect", [("ChatGPT", "은", "는", "는"), ("유니티", "은", "는", "는"),
                                             ("C언어", "은", "는", "는"), ("HTML · CSS", "은", "는", "는"),
                                             ("C++", "은", "는", "은"), ("팅커캐드", "을", "를", "를")])
def test_josa(word, a, b, expect):
    assert cu.josa(word, a, b) == expect


def test_hub(client):
    r = client.get("/curriculum")
    assert r.status_code == 200
    p = _P(); p.feed(r.text)
    assert p.h1 == 1
    subj = {l for l in p.links if l.startswith("/curriculum/")}
    assert subj == {f"/curriculum/{s}" for s in cu.SLUGS}
    lds = [json.loads(x) for x in p.ld]
    types = {x["@type"] for x in lds}
    assert {"ItemList", "FAQPage", "EducationalOrganization"} <= types or {"ItemList", "FAQPage"} <= types
    il = next(x for x in lds if x["@type"] == "ItemList")
    assert len(il["itemListElement"]) == 53
    assert r.text.count('class="cu-hot"') == 10
    vis = _visible(r.text)
    for f in FORBIDDEN:
        assert not re.search(f, vis), f
    assert '<a href="/curriculum">커리큘럼</a>' in r.text   # 공통 푸터 링크


@pytest.mark.parametrize("slug", cu.SLUGS)
def test_subject(client, slug):
    s = cu.BY_SLUG[slug]
    r = client.get(f"/curriculum/{slug}")
    assert r.status_code == 200
    p = _P(); p.feed(r.text)
    assert p.h1 == 1
    assert f"<title>{cu.page_title(s)}</title>" in r.text.replace("&amp;", "&")
    lds = [json.loads(x) for x in p.ld]
    course = next(x for x in lds if x["@type"] == "Course")
    assert course["url"].endswith(f"/curriculum/{slug}") and course["provider"]["name"] == "케빈샘AI코딩학원"
    assert any(x["@type"] == "FAQPage" for x in lds) and any(x["@type"] == "BreadcrumbList" for x in lds)
    for img in p.imgs:
        if img.startswith("/static/site/images/curriculum/"):
            assert client.get(img).status_code == 200, img
    for l in p.links:
        if l.startswith("/curriculum/"):
            assert l.split("/")[2].split("#")[0] in cu.BY_SLUG, l
    vis = _visible(r.text)
    for f in FORBIDDEN:
        assert not re.search(f, vis), (slug, f)
    assert ("학원 계정으로, 멘토 지도 아래" in vis) == s["ai"]
    assert ("성인 1:1 AI활용 과정" in vis) == s["ai"]
    assert ("1:1" in vis) == s["ai"]   # 청소년 과목에 1:1 표현 금지(성인 안내 줄만)
    assert ("인기 과목" in vis) == s["hot"]


def test_unknown_404(client):
    assert client.get("/curriculum/not-a-subject").status_code == 404


def test_youth_links(client):
    t = client.get("/youth").text
    assert 'href="/curriculum"' in t and 'href="/curriculum/unity"' in t and 'href="/curriculum/roblox"' in t


UNIFIED_BLOG = os.path.join(os.path.dirname(__file__), "..", "..", "kevinsaem_unified", "app", "routers", "blog.py")


@pytest.mark.skipif(not os.path.exists(UNIFIED_BLOG), reason="unified 저장소 없음")
def test_sitemap_slugs_in_sync():
    """사이트맵(unified blog.py _CURRICULUM_SLUGS)과 과목 목록이 같아야 함 — 과목 추가·삭제 시 둘 다 고칠 것."""
    src = open(UNIFIED_BLOG, encoding="utf-8").read()
    block = src.split("_CURRICULUM_SLUGS = [", 1)[1].split("]", 1)[0]
    assert re.findall(r'"([^"]+)"', block) == cu.SLUGS
