"""홈페이지 작품소개(/works) — 학생 광장(게임웹)의 공개 작품을 서버에서 읽어 옴 (2026-12-25 원장 결정).

게임웹 /api/home-works 가 이름 가림·대표 그림 확인·숨김 처리까지 끝낸 목록을 준다.
여기서는 3분 동안 기억해 두고(매 방문마다 묻지 않음), 모양이 이상한 항목은 버린다.
게임웹이 잠깐 안 되면 마지막으로 받은 목록을 그대로 쓴다.
"""
from __future__ import annotations

import os
import re
import time

import httpx

GAME_API_BASE = os.getenv("GAME_API_BASE", "http://127.0.0.1:8700")
CACHE_SEC = 180
CATS = {"game": "게임", "web": "웹", "app": "앱", "code": "코드"}
BANDS = {"elem": "초등", "mid": "중등", "high": "고등"}
_cache: dict = {"at": 0.0, "data": None}


def _clean(it: dict) -> dict | None:
    try:
        url, thumb = str(it["url"]), str(it["thumbnail"])
        if not url.startswith("https://") or not thumb.startswith("https://"):
            return None
        if it.get("band") not in BANDS or it.get("category") not in CATS:
            return None
        return {
            "title": str(it.get("title") or "")[:80],
            "description": str(it.get("description") or "")[:80],
            "author": str(it.get("author") or "")[:20],
            "grade": str(it.get("grade") or "")[:4],
            "band": it["band"],
            "category": it["category"],
            "stack": str(it.get("stack") or "")[:60],
            "url": url,
            "thumbnail": thumb,
        }
    except (KeyError, TypeError):
        return None


def _grade_key(g: str) -> tuple[int, int]:
    order = {"초": 0, "중": 1, "고": 2}
    m = re.search(r"\d+", g)
    return (order.get(g[:1], 9), int(m.group()) if m else 0)


def summarize(items: list[dict], students: int) -> dict:
    grades = sorted({i["grade"] for i in items if i["grade"]}, key=_grade_key)
    return {
        "works": items,
        "count": len(items),
        "students": students,
        "grade_range": f"{grades[0]}~{grades[-1]}" if len(grades) > 1 else (grades[0] if grades else ""),
        "band_counts": {k: sum(1 for i in items if i["band"] == k) for k in BANDS},
        "cat_counts": {k: sum(1 for i in items if i["category"] == k) for k in CATS},
    }


async def load() -> dict | None:
    """작품 목록. 처음부터 한 번도 못 받았으면 None."""
    now = time.monotonic()
    if _cache["data"] is not None and now - _cache["at"] < CACHE_SEC:
        return _cache["data"]
    try:
        async with httpx.AsyncClient(timeout=4.0) as c:
            r = await c.get(GAME_API_BASE + "/api/home-works")
            r.raise_for_status()
            body = r.json()
        items = [x for x in (_clean(i) for i in body.get("items", [])) if x]
        data = summarize(items, int(body.get("students") or 0))
        _cache.update(at=now, data=data)
        return data
    except Exception:
        return _cache["data"]
