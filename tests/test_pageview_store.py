"""방문·상담 버튼 클릭 기록 (서버 안 SQLite 파일) — 2026-12-23."""
import sqlite3

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def store(tmp_path, monkeypatch):
    from app.services import pageview_store
    monkeypatch.setattr(pageview_store, "DB_PATH", str(tmp_path / "pv.db"))
    monkeypatch.setattr(pageview_store, "_ready", False)
    return pageview_store


def _rows(store):
    c = sqlite3.connect(store.DB_PATH)
    c.row_factory = sqlite3.Row
    r = [dict(x) for x in c.execute("SELECT * FROM page_event ORDER BY id")]
    c.close()
    return r


IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Mobile/15E148"


def test_record_view(store):
    from app.services.pageview_service import record_pageview
    record_pageview("/youth", "utm_source=instagram&utm_campaign=w", "https://www.google.com/search?q=x", IPHONE, "1.2.3.4")
    r = _rows(store)[0]
    assert (r["kind"], r["path"], r["ref_host"], r["utm_source"], r["utm_campaign"], r["device"]) == \
        ("view", "/youth", "google.com", "instagram", "w", "mobile")
    assert len(r["created_at"]) == 19


def test_record_click_valid_dedupe_and_reject(store):
    from app.services.pageview_service import record_click
    assert record_click("naver", "/elementary/", "", IPHONE, "1.1.1.1") is True
    assert record_click("naver", "/elementary", "", IPHONE, "1.1.1.1") is False   # 10초 안 연타
    assert record_click("kakao", "/elementary", "", IPHONE, "1.1.1.1") is True    # 다른 버튼
    assert record_click("evil", "/elementary", "", IPHONE, "1.1.1.1") is False    # 모르는 버튼
    assert record_click("tel", "/<script>", "", IPHONE, "1.1.1.1") is False       # 이상한 주소
    rows = _rows(store)
    assert [(r["kind"], r["path"], r["target"]) for r in rows] == [
        ("click", "/elementary", "naver"), ("click", "/elementary", "kakao")]


def test_endpoint_and_middleware(store):
    import main
    client = TestClient(main.app)  # startup(실DB 연결) 없이
    r = client.post("/t/click", content="t=tel&p=/youth",
                    headers={"user-agent": IPHONE, "content-type": "application/x-www-form-urlencoded"})
    assert r.status_code == 204
    # 봇은 기록 안 함
    client.post("/t/click", content="t=tel&p=/youth", headers={"user-agent": "Googlebot"})
    # 엉터리 본문도 204
    assert client.post("/t/click", content="garbage", headers={"user-agent": IPHONE}).status_code == 204
    client.get("/elementary", headers={"user-agent": IPHONE})
    client.get("/curriculum", headers={"user-agent": IPHONE})
    kinds = [(r["kind"], r["path"], r["target"]) for r in _rows(store)]
    assert ("click", "/youth", "tel") in kinds
    assert ("view", "/elementary", "") in kinds
    assert ("view", "/curriculum", "") in kinds
    assert sum(1 for k in kinds if k[0] == "click") == 1


def test_base_has_click_beacon():
    src = open("templates/site/base.html", encoding="utf-8").read()
    assert "/t/click" in src and "sendBeacon" in src
