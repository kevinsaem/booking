# app/services/pageview_store.py
# 랜딩페이지 방문·상담 버튼 클릭 기록 저장소 (서버 안 SQLite 파일)
#
# 2026-12-23: 옛 MS-SQL(ek_PageView) 로그인이 11/23부터 거부되어 기록이 끊김 → 서버 안 파일로 옮김.
# - 방문(kind='view')과 상담 버튼 클릭(kind='click')을 같은 파일에 저장한다.
# - 관리자 시스템(/opt/admin)이 이 파일을 읽기 전용으로 열어 통계 화면을 만든다.
# - 저장 실패는 페이지 응답에 영향을 주지 않는다(호출하는 쪽에서 예외를 삼킴).

from __future__ import annotations

import os
import sqlite3
import threading
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

_KST = ZoneInfo("Asia/Seoul")
_BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.environ.get("PAGEVIEW_DB_PATH") or os.path.join(_BASE, "data", "pageview.db")

# 상담 버튼 종류 (화면에서 보내는 값 → 저장값). 이 목록 밖의 값은 버린다.
CLICK_TARGETS = {"naver": "네이버 예약", "kakao": "카카오톡 상담", "tel": "전화",
                 "saylearn": "세이런 (펫 신청 완료 화면)", "home": "학원 둘러보기 (펫 신청 완료 화면)"}

_lock = threading.Lock()
_ready = False


def _connect() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=5)
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def ensure_store() -> None:
    """파일·테이블이 없으면 만든다 (서버 시작 시 1회)."""
    global _ready
    with _lock:
        conn = _connect()
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS page_event (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL DEFAULT 'view',   -- view | click
                    path TEXT NOT NULL,                  -- 방문한 페이지 / 클릭이 일어난 페이지
                    target TEXT DEFAULT '',              -- click일 때: naver | kakao | tel
                    query TEXT DEFAULT '',
                    referrer TEXT DEFAULT '',
                    ref_host TEXT DEFAULT '',
                    utm_source TEXT DEFAULT '',
                    utm_medium TEXT DEFAULT '',
                    utm_campaign TEXT DEFAULT '',
                    device TEXT DEFAULT '',
                    user_agent TEXT DEFAULT '',
                    ip TEXT DEFAULT '',
                    created_at TEXT NOT NULL              -- KST 'YYYY-MM-DD HH:MM:SS'
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS ix_pe_kind_date ON page_event(kind, created_at)")
            conn.execute("CREATE INDEX IF NOT EXISTS ix_pe_path ON page_event(path)")
            conn.commit()
        finally:
            conn.close()
        _ready = True


def _now() -> datetime:
    return datetime.now(_KST).replace(tzinfo=None)


def add_event(kind: str, path: str, *, target: str = "", query: str = "", referrer: str = "",
              ref_host: str = "", utm: tuple = ("", "", ""), device: str = "",
              user_agent: str = "", ip: str = "", dedupe_seconds: int = 0) -> bool:
    """기록 1건 추가. dedupe_seconds>0 이면 같은 ip·페이지·버튼이 그 시간 안에 또 오면 건너뜀(연타 방지).
    추가했으면 True."""
    if not _ready:
        ensure_store()
    now = _now()
    row = (
        kind, (path or "/")[:200], (target or "")[:20], (query or "")[:500],
        (referrer or "")[:500], (ref_host or "")[:100],
        (utm[0] or "")[:100], (utm[1] or "")[:100], (utm[2] or "")[:200],
        (device or "")[:10], (user_agent or "")[:500], (ip or "")[:45],
        now.strftime("%Y-%m-%d %H:%M:%S"),
    )
    with _lock:
        conn = _connect()
        try:
            if dedupe_seconds > 0:
                since = (now - timedelta(seconds=dedupe_seconds)).strftime("%Y-%m-%d %H:%M:%S")
                dup = conn.execute(
                    "SELECT 1 FROM page_event WHERE kind=? AND path=? AND target=? AND ip=? AND created_at>=? LIMIT 1",
                    (row[0], row[1], row[2], row[11], since),
                ).fetchone()
                if dup:
                    return False
            conn.execute(
                """INSERT INTO page_event (kind, path, target, query, referrer, ref_host,
                       utm_source, utm_medium, utm_campaign, device, user_agent, ip, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                row,
            )
            conn.commit()
            return True
        finally:
            conn.close()
