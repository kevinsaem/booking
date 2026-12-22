# app/routers/site_pages.py
# 홈페이지 라우터 (kevinsaem_2026에서 통합)
# 라우트: /, /youth, /adult, /corporate, /autobiography, /privacy, /refund, /tuition/*

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from app.database import execute_query

router = APIRouter(tags=["site"])
templates = Jinja2Templates(directory="templates")


@router.get("/", response_class=HTMLResponse)
async def home(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "site/index.html")


@router.get("/youth", response_class=HTMLResponse)
async def youth(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "site/youth.html")


@router.get("/teen", response_class=HTMLResponse)
async def teen(request: Request) -> HTMLResponse:
    """중등 — 고민(스스로 공부 못하는 이유)으로 시작, 세이런 → 코딩·AI 진로 (2026-12-22)"""
    return templates.TemplateResponse(request, "site/teen.html")


@router.get("/elementary", response_class=HTMLResponse)
async def elementary(request: Request) -> HTMLResponse:
    """초등 — 고민(보는 아이→만드는 아이)으로 시작, 세이런 → 학년별 시작 → 작품 (2026-12-22)"""
    return templates.TemplateResponse(request, "site/elementary.html")


@router.get("/adult", response_class=HTMLResponse)
async def adult(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "site/adult.html")


@router.get("/autobiography", response_class=HTMLResponse)
async def autobiography(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "site/autobiography.html")


@router.get("/corporate", response_class=HTMLResponse)
async def corporate(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "site/corporate.html")


@router.get("/curriculum", response_class=HTMLResponse)
async def curriculum(request: Request) -> HTMLResponse:
    """커리큘럼 대문 — 3단계 로드맵 + 분야별 과목 카드 (2026-12-18)."""
    from app.services import curriculum as cu
    wall_slugs = ["claude-code", "chatgpt", "gemini", "roblox", "unity", "python", "unreal", "scratch",
                  "arduino", "blender", "flutter", "react", "godot", "n8n", "html-css", "microbit", "canva", "javascript"]
    ctx = {"cats": cu.CATS, "total": len(cu.SLUGS), "roadmap": cu.ROADMAP, "habits": cu.COMMON_HABITS,
           "faq": cu.HUB_FAQ, "wall": [cu.BY_SLUG[s] for s in wall_slugs], "jsonld": cu.hub_jsonld()}
    return templates.TemplateResponse(request, "site/curriculum.html", ctx)


@router.get("/curriculum/{slug}", response_class=HTMLResponse)
async def curriculum_subject(request: Request, slug: str) -> HTMLResponse:
    """과목 페이지 — 53과목 공통 틀. 없는 과목은 404."""
    from app.services import curriculum as cu
    s = cu.get_subject(slug)
    if not s:
        raise HTTPException(status_code=404)
    ctx = {"s": s, "title": cu.page_title(s), "description": cu.page_description(s),
           "jsonld": cu.subject_jsonld(s), "josa": cu.josa}
    return templates.TemplateResponse(request, "site/curriculum_subject.html", ctx)


@router.get("/mymission")
async def mymission(request: Request) -> RedirectResponse:
    """옛 '나만의 미션' 랜딩 → 세이런 소개로 영구 이동 (2026-12-14 사장님 결정).
    옛 페이지는 '교과학습·과목명' 문구가 있어 공개하지 않는다(세이런 소개 규칙). 템플릿 파일은 보관만."""
    return RedirectResponse(url="https://game.kevinsaem.com/saylearn.html", status_code=301)


@router.get("/reading", response_class=HTMLResponse)
async def reading(request: Request) -> HTMLResponse:
    """독서·필사 소개 — 타자 필사 도서관 공개 소개 (검색 키워드 '초등 필사', 2026-12-14)"""
    return templates.TemplateResponse(request, "site/reading.html")


@router.get("/typing", response_class=HTMLResponse)
async def typing(request: Request) -> HTMLResponse:
    """무료 타자 연습 — 로그인 없이 누구나 (검색 키워드 '타자 연습', 2026-12-14). 저장 없음, 브라우저 안에서만 계산"""
    return templates.TemplateResponse(request, "site/typing.html")


@router.get("/services", response_class=HTMLResponse)
async def services(request: Request) -> HTMLResponse:
    """우리가 만든 서비스 — 학원이 직접 개발·운영하는 서비스 포트폴리오"""
    return templates.TemplateResponse(request, "site/services.html")


@router.get("/winter", response_class=HTMLResponse)
async def winter(request: Request) -> HTMLResponse:
    """안산 겨울방학 특강 — 세이런 자기주도 학습 (SEO 랜딩)"""
    return templates.TemplateResponse(request, "site/winter.html")


@router.get("/privacy", response_class=HTMLResponse)
async def privacy(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "site/privacy.html")


@router.get("/refund", response_class=HTMLResponse)
async def refund(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "site/refund.html")


@router.get("/tuition/youth", response_class=HTMLResponse)
async def tuition_youth(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "site/tuition-youth.html")



@router.get("/tuition/corporate", response_class=HTMLResponse)
async def tuition_corporate(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "site/tuition-corporate.html")



@router.get("/corporate-survey", response_class=HTMLResponse)
async def corporate_survey(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "site/corporate-survey.html")


@router.get("/plaza")
async def plaza():
    """작품소개 중계: 클릭 수 기록(미들웨어) 후 game.kevinsaem.com으로 이동"""
    return RedirectResponse("https://game.kevinsaem.com/plaza.html", status_code=302)


@router.get("/campus", response_class=HTMLResponse)
async def campus(request: Request) -> HTMLResponse:
    """캠퍼스 안내 페이지 (전체 캠퍼스 + 사진)"""
    campuses = execute_query("""
        SELECT * FROM ek_EduCenter
        ORDER BY edc_SortOrder ASC, edc_Idx ASC
    """)

    # 각 캠퍼스에 사진 목록 추가
    for c in campuses:
        photos = execute_query(
            "SELECT * FROM ek_CampusPhoto WHERE edc_idx = ? ORDER BY sort_order ASC, photo_id ASC",
            (c["edc_Idx"],)
        )
        c["photos"] = photos

    return templates.TemplateResponse(request, "site/campus.html", {"campuses": campuses})
