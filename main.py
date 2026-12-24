# main.py
# FastAPI 앱 진입점
# 라우터 등록, 미들웨어, 정적 파일, 보안 헤더

import sys
from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
try:
    from starlette.middleware.gzip import GZIPMiddleware
except ImportError:
    GZIPMiddleware = None
from starlette.concurrency import run_in_threadpool
from app.config import settings
from app.database import init_db, close_db
from app.routers import booking_pages, admin_pages, api, auth, payment, teacher_pages, message, agreement, site_pages
from app.services.pageview_service import OUTBOUND_PAGES, is_bot, is_tracked, record_pageview, record_click
from app.services.pageview_store import ensure_store as ensure_pageview_store

# 프로덕션 JWT 시크릿 키 검증
if settings.DB_MODE == "production" and "not-for-production" in settings.JWT_SECRET:
    print("❌ 프로덕션 모드에서 개발용 JWT_SECRET을 사용할 수 없습니다.")
    print("   .env 파일에서 JWT_SECRET을 강력한 랜덤 값으로 변경하세요:")
    print('   python -c "import secrets; print(secrets.token_hex(32))"')
    sys.exit(1)

# Swagger UI: 프로덕션에서 비활성화
is_prod = settings.DB_MODE == "production"

app = FastAPI(
    title="케빈샘AI코딩학원",
    version="3.1",
    docs_url=None if is_prod else "/api/docs",
    redoc_url=None,
)

# GZip 압축 (HTML/CSS/JS 전송 크기 70% 감소)
if GZIPMiddleware:
    app.add_middleware(GZIPMiddleware, minimum_size=500)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# 보안 헤더 미들웨어
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if is_prod:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    # 정적 파일 캐싱
    if "/static/" in str(request.url):
        response.headers["Cache-Control"] = "public, max-age=604800"
    return response


# 랜딩페이지 방문 기록 미들웨어 (봇 제외, 응답 성공 시에만)
@app.middleware("http")
async def pageview_tracker(request: Request, call_next):
    response: Response = await call_next(request)
    try:
        path = request.url.path.rstrip("/") or "/"
        # 일반 랜딩페이지는 200 응답만, 외부 중계 경로(/plaza 등)는 리다이렉트 시점에 기록
        ok = response.status_code == 200 or (
            path in OUTBOUND_PAGES and response.status_code in (302, 307, 308)
        )
        if (
            request.method == "GET"
            and is_tracked(path)
            and ok
            and not is_bot(request.headers.get("user-agent", ""))
        ):
            referrer = request.headers.get("referer", "")
            ua = request.headers.get("user-agent", "")
            ip = _client_ip(request)
            await run_in_threadpool(record_pageview, path, request.url.query, referrer, ua, ip)
    except Exception as e:
        print(f"⚠️ 방문 기록 실패 (응답에는 영향 없음): {e}")
    return response


def _client_ip(request: Request) -> str:
    return request.headers.get("x-forwarded-for", "").split(",")[0].strip() \
        or (request.client.host if request.client else "")


# 상담 버튼(네이버 예약·카톡·전화) 클릭 기록 — 화면이 navigator.sendBeacon 으로 보냄 (2026-12-23)
# 본문: t=naver|kakao|tel & p=/youth  (form-urlencoded). 항상 204, 이상한 값은 조용히 버림.
@app.post("/t/click", include_in_schema=False)
async def track_click(request: Request):
    try:
        ua = request.headers.get("user-agent", "")
        if not is_bot(ua):
            from urllib.parse import parse_qs
            body = (await request.body())[:1000].decode("utf-8", "ignore")
            q = parse_qs(body)
            target = (q.get("t") or [""])[0]
            page = (q.get("p") or [""])[0]
            await run_in_threadpool(record_click, target, page,
                                    request.headers.get("referer", ""), ua, _client_ip(request))
    except Exception as e:
        print(f"⚠️ 버튼 클릭 기록 실패 (응답에는 영향 없음): {e}")
    return Response(status_code=204)


# SEO: robots.txt, sitemap.xml (static 마운트 전에 등록)
@app.get("/robots.txt", include_in_schema=False)
async def robots():
    return FileResponse("static/robots.txt", media_type="text/plain")


@app.get("/llms.txt", include_in_schema=False)
async def llms_txt():
    """AI 검색용 사이트 안내문 (2026-12-23 AI검색 점검, 원장 승인)"""
    return FileResponse("static/llms.txt", media_type="text/plain; charset=utf-8")


@app.get("/sitemap.xml", include_in_schema=False)
async def sitemap():
    return FileResponse("static/sitemap.xml", media_type="application/xml")

@app.api_route("/BingSiteAuth.xml", methods=["GET", "HEAD"], include_in_schema=False)
async def bing_verification():
    """빙 웹마스터 도구 소유 확인 파일 (2026-12-23 원장 요청)"""
    return FileResponse("static/BingSiteAuth.xml", media_type="application/xml")

@app.api_route("/f2c4bb8354114fa69d8ce745f0630453.txt", methods=["GET", "HEAD"], include_in_schema=False)
async def indexnow_key():
    """IndexNow 키 파일 — 새 글 주소를 빙에 바로 알릴 때 우리 사이트 것임을 확인 (2026-12-24 원장 결정)"""
    return FileResponse("static/f2c4bb8354114fa69d8ce745f0630453.txt", media_type="text/plain")

@app.get("/googlef5954532d359599b.html", include_in_schema=False)
async def google_verification():
    return FileResponse("static/googlef5954532d359599b.html", media_type="text/html")


# 정적 파일 (CSS, JS)
app.mount("/static", StaticFiles(directory="static"), name="static")

# 라우터 등록
app.include_router(site_pages.router)        # 홈페이지: /, /youth, /adult, /corporate, /privacy, /refund
app.include_router(auth.router)              # 카카오 로그인: /auth/*
app.include_router(payment.router)         # 결제 (토스): /booking/payment/*
app.include_router(message.router)        # 메시지: /message/*
app.include_router(agreement.router)      # 전자서명: /booking/agreement/*
app.include_router(booking_pages.router)   # 수강생 웹: /booking/*
app.include_router(teacher_pages.router)  # 강사 포털: /teacher/*
app.include_router(admin_pages.router)     # 관리자 웹: /admin/*
app.include_router(api.router)             # JSON API: /api/v1/*


# 앱 시작/종료 시 DB 연결 관리
@app.on_event("startup")
async def startup():
    await init_db()
    try:
        ensure_pageview_store()  # 방문·클릭 기록 파일 (data/pageview.db)
    except Exception as e:
        print(f"⚠️ 방문 기록 파일 준비 실패: {e}")


@app.on_event("shutdown")
async def shutdown():
    await close_db()


# 설문 페이지
@app.get("/survey")
async def survey():
    return FileResponse("education/ai-training-survey.html", media_type="text/html")


# 헬스체크
@app.get("/health")
async def health():
    return {"status": "healthy", "version": "3.1"}
