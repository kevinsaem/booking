# app/services/pageview_service.py
# 랜딩페이지 방문 기록 서비스 (마케팅 반응 측정용 — 가능한 많은 정보 수집)
# - ensure_pageview_table(): 서버 시작 시 테이블 자동 생성 (SQLite/MS-SQL 모두)
# - record_pageview(): 방문 1건 기록 (미들웨어에서 호출)
# 통계 화면은 관리자 시스템 프로젝트에서 조회 전용으로 구현한다.
# 수집 항목 명세: 작업지시서_접속통계_관리자메뉴.md
# 2026-12-23: 저장 위치를 옛 MS-SQL → 서버 안 SQLite 파일(pageview_store)로 변경. 상담 버튼 클릭도 기록.

import re
from urllib.parse import urlparse, parse_qs
from app.database import execute_query, DB_MODE
from app.services import pageview_store

# 통계를 수집하는 랜딩페이지 (경로 → 관리자 화면 표시 이름)
LANDING_PAGES = {
    "/": "홈 (메인)",
    "/youth": "중·고등과정",
    "/teen": "중등(→중·고등 이동)",
    "/elementary": "초등과정",
    "/adult": "성인 1:1 AI활용",
    "/corporate": "기업 AI교육",
    "/autobiography": "AI자서전 출판",
    "/campus": "캠퍼스",
    "/curriculum": "커리큘럼",
    "/reading": "독서·글쓰기",
    "/winter": "겨울방학 특강",
    "/typing": "타자 연습",
    "/services": "우리가 만든 서비스",
    "/corporate-survey": "기업 설문",
    "/tuition/youth": "청소년 수강료",
    "/tuition/corporate": "기업 수강료",
    "/privacy": "개인정보처리방침",
    "/refund": "환불 규정",
    "/pet": "반려동물 인사 영상 신청",
    "/pet/videos": "반려동물 인사 영상 — 만들어 드린 영상",
    "/works": "작품소개",
}

# 외부 사이트로 넘겨주는 중계 경로 (302 리다이렉트 시점에 클릭 1건 기록)
OUTBOUND_PAGES = {
    "/plaza": "옛 작품소개 주소 (→ /works)",
    "/saylearn": "세이런 안내 (game.kevinsaem.com)",
}

TRACKED_PAGES = {**LANDING_PAGES, **OUTBOUND_PAGES}
# 앞부분만 맞으면 기록하는 경로 (커리큘럼 과목별 상세 등)
TRACKED_PREFIXES = ("/curriculum/",)

_SAFE_PATH = re.compile(r"^/[A-Za-z0-9/_\-]{0,100}$")


def is_tracked(path: str) -> bool:
    return path in TRACKED_PAGES or any(path.startswith(p) for p in TRACKED_PREFIXES)


def clean_page_path(raw: str) -> str:
    """화면에서 보낸 페이지 주소를 안전한 형태로 (모양이 이상하면 '')."""
    p = (raw or "").split("?")[0].split("#")[0].strip()
    p = p.rstrip("/") or "/"
    return p if _SAFE_PATH.match(p) else ""

# 봇/크롤러 User-Agent 키워드 (통계에서 제외)
_BOT_KEYWORDS = (
    "bot", "crawler", "spider", "slurp", "curl", "wget",
    "python-requests", "httpx", "headless", "lighthouse",
    "yeti", "daumoa", "facebookexternalhit", "kakaotalk-scrap",
    "whatsapp", "telegrambot", "monitoring", "uptime",
)


def is_bot(user_agent: str) -> bool:
    """봇/크롤러 여부 판별 (User-Agent 기반)"""
    if not user_agent:
        return True
    ua = user_agent.lower()
    return any(k in ua for k in _BOT_KEYWORDS)


def _ref_host(referrer: str) -> str:
    """유입 출처 URL에서 도메인만 추출 (www. 제거) — 예: https://www.google.com/search → google.com"""
    if not referrer:
        return ""
    try:
        host = urlparse(referrer).netloc.lower()
        return host[4:] if host.startswith("www.") else host
    except Exception:
        return ""


def _device_type(user_agent: str) -> str:
    """기기 구분: mobile / tablet / pc"""
    ua = user_agent or ""
    if re.search(r"iPad|Tablet", ua, re.IGNORECASE) or ("Android" in ua and "Mobile" not in ua):
        return "tablet"
    if re.search(r"Mobile|Android|iPhone|iPod|BlackBerry|IEMobile", ua, re.IGNORECASE):
        return "mobile"
    return "pc"


def _parse_utm(query_string: str) -> tuple:
    """쿼리스트링에서 UTM 마케팅 파라미터 추출 → (source, medium, campaign)"""
    if not query_string:
        return "", "", ""
    try:
        q = parse_qs(query_string)
        get = lambda k: (q.get(k) or [""])[0]
        return get("utm_source"), get("utm_medium"), get("utm_campaign")
    except Exception:
        return "", "", ""


# 스키마 동기화 대상 컬럼: 컬럼명 → (SQLite 타입, MS-SQL 타입)
# 컬럼을 새로 추가하면 여기에도 등록할 것 — 기존 테이블에 자동으로 ALTER 된다.
_SYNC_COLUMNS = {
    "pv_query": ("TEXT DEFAULT ''", "NVARCHAR(500) DEFAULT ''"),
    "pv_ref_host": ("TEXT DEFAULT ''", "VARCHAR(100) DEFAULT ''"),
    "pv_utm_source": ("TEXT DEFAULT ''", "NVARCHAR(100) DEFAULT ''"),
    "pv_utm_medium": ("TEXT DEFAULT ''", "NVARCHAR(100) DEFAULT ''"),
    "pv_utm_campaign": ("TEXT DEFAULT ''", "NVARCHAR(200) DEFAULT ''"),
    "pv_device": ("TEXT DEFAULT ''", "VARCHAR(10) DEFAULT ''"),
}


def _sync_missing_columns() -> None:
    """구버전 스키마로 만들어진 테이블에 빠진 컬럼을 자동 추가 (재발 방지)"""
    if DB_MODE == "development":
        rows = execute_query("SELECT name FROM pragma_table_info('ek_PageView')")
        existing = {r["name"] for r in rows}
    else:
        rows = execute_query(
            "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'ek_PageView'"
        )
        existing = {r["COLUMN_NAME"] for r in rows}
    if not existing:
        return
    for col, (sqlite_type, mssql_type) in _SYNC_COLUMNS.items():
        if col not in existing:
            if DB_MODE == "development":
                execute_query(f"ALTER TABLE ek_PageView ADD COLUMN {col} {sqlite_type}", fetch="none")
            else:
                execute_query(f"ALTER TABLE ek_PageView ADD {col} {mssql_type}", fetch="none")
            print(f"🔧 ek_PageView 컬럼 추가: {col}")


def ensure_pageview_table() -> None:
    """ek_PageView 테이블이 없으면 생성, 있으면 빠진 컬럼 자동 추가 (배포 시 수동 마이그레이션 불필요)"""
    if DB_MODE == "development":
        execute_query("""
            CREATE TABLE IF NOT EXISTS ek_PageView (
                pv_id INTEGER PRIMARY KEY AUTOINCREMENT,
                pv_path TEXT NOT NULL,
                pv_query TEXT DEFAULT '',
                pv_referrer TEXT DEFAULT '',
                pv_ref_host TEXT DEFAULT '',
                pv_utm_source TEXT DEFAULT '',
                pv_utm_medium TEXT DEFAULT '',
                pv_utm_campaign TEXT DEFAULT '',
                pv_device TEXT DEFAULT '',
                pv_user_agent TEXT DEFAULT '',
                pv_ip TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now','localtime'))
            )
        """, fetch="none")
        execute_query(
            "CREATE INDEX IF NOT EXISTS IX_PageView_path_date ON ek_PageView(pv_path, created_at)",
            fetch="none"
        )
        execute_query(
            "CREATE INDEX IF NOT EXISTS IX_PageView_date ON ek_PageView(created_at)",
            fetch="none"
        )
    else:
        execute_query("""
            IF OBJECT_ID('ek_PageView', 'U') IS NULL
            BEGIN
                CREATE TABLE ek_PageView (
                    pv_id INT IDENTITY(1,1) PRIMARY KEY,
                    pv_path VARCHAR(100) NOT NULL,
                    pv_query NVARCHAR(500) DEFAULT '',
                    pv_referrer NVARCHAR(500) DEFAULT '',
                    pv_ref_host VARCHAR(100) DEFAULT '',
                    pv_utm_source NVARCHAR(100) DEFAULT '',
                    pv_utm_medium NVARCHAR(100) DEFAULT '',
                    pv_utm_campaign NVARCHAR(200) DEFAULT '',
                    pv_device VARCHAR(10) DEFAULT '',
                    pv_user_agent NVARCHAR(500) DEFAULT '',
                    pv_ip VARCHAR(45) DEFAULT '',
                    created_at DATETIME2 DEFAULT GETDATE()
                );
                CREATE INDEX IX_PageView_path_date ON ek_PageView(pv_path, created_at);
                CREATE INDEX IX_PageView_date ON ek_PageView(created_at);
            END
        """, fetch="none")
    _sync_missing_columns()
    print("✅ ek_PageView 테이블 준비 완료 (랜딩페이지 접속통계)")


def record_pageview(path: str, query_string: str, referrer: str, user_agent: str, ip: str) -> None:
    """방문 1건 기록 (실패해도 페이지 응답에는 영향 없음 — 호출하는 쪽에서 예외 처리)"""
    pageview_store.add_event(
        "view", path,
        query=query_string or "",
        referrer=referrer or "",
        ref_host=_ref_host(referrer),
        utm=_parse_utm(query_string),
        device=_device_type(user_agent),
        user_agent=user_agent or "",
        ip=ip or "",
    )


def record_click(target: str, page: str, referrer: str, user_agent: str, ip: str) -> bool:
    """상담 버튼(네이버 예약·카톡·전화) 클릭 1건 기록. 버튼 종류·페이지가 이상하면 버림.
    같은 사람이 같은 버튼을 10초 안에 또 누르면 한 번으로 친다."""
    if target not in pageview_store.CLICK_TARGETS:
        return False
    page = clean_page_path(page)
    if not page:
        return False
    return pageview_store.add_event(
        "click", page, target=target,
        referrer=referrer or "", ref_host=_ref_host(referrer),
        device=_device_type(user_agent), user_agent=user_agent or "", ip=ip or "",
        dedupe_seconds=10,
    )
