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


@router.get("/teen")
async def teen(request: Request) -> RedirectResponse:
    """옛 중등 페이지 → 중·고등과정(/youth)으로 영구 이동 (2026-12-22 원장 결정). 템플릿 teen.html 은 보관만."""
    return RedirectResponse(url="/youth", status_code=301)


@router.get("/saylearn")
@router.get("/saylearn/")
async def saylearn(request: Request) -> RedirectResponse:
    """www.kevinsaem.com/saylearn → 세이런 안내(학년 고르는 화면, 게임웹)로 이동 (2026-12-24 원장 결정).
    소개 페이지가 바뀔 수 있어 임시 이동(302). 붙어 온 ?from= 같은 꼬리표는 그대로 넘긴다."""
    q = request.url.query
    return RedirectResponse(url="https://game.kevinsaem.com/saylearn.html" + (f"?{q}" if q else ""), status_code=302)


@router.get("/pet", response_class=HTMLResponse)
async def pet(request: Request) -> HTMLResponse:
    """반려동물 인사 영상 무료 신청 (2026-12-24 원장 지시). 접수·관리자는 관리자 앱(/api/pet/*, /admin/pet-greetings)."""
    return templates.TemplateResponse(request, "site/pet.html")


@router.get("/pet/videos", response_class=HTMLResponse)
async def pet_videos(request: Request) -> HTMLResponse:
    """만들어 드린 영상 — 블로그처럼 최신 편부터 (2026-12-25 원장 지시). 목록은 관리자 앱 /api/pet/showcase."""
    return templates.TemplateResponse(request, "site/pet_videos.html")


@router.get("/elementary", response_class=HTMLResponse)
async def elementary(request: Request) -> HTMLResponse:
    """초등과정 — 묻는 습관·다섯 영역 기초(세이런) → 만들기(코딩) (2026-12-22 재기획)"""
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


@router.get("/works", response_class=HTMLResponse)
async def works(request: Request) -> HTMLResponse:
    """작품소개 — 학생 광장 공개 작품을 손님용으로(이름 가림·대표 그림 있는 초중고 작품). 2026-12-25 원장 결정."""
    from app.services import home_works as hw
    data = await hw.load()
    return templates.TemplateResponse(request, "site/works.html", {"data": data, "CATS": hw.CATS, "BANDS": hw.BANDS})


@router.get("/plaza")
async def plaza():
    """옛 작품소개 주소 — 2026-12-25부터 홈페이지 작품소개(/works)로 이동 (학생 광장은 game.kevinsaem.com 그대로)"""
    return RedirectResponse("/works", status_code=302)


@router.get("/campus", response_class=HTMLResponse)
async def campus(request: Request) -> HTMLResponse:
    """캠퍼스 안내 페이지 (전체 캠퍼스 + 사진)"""
    campuses = execute_query("""
        SELECT * FROM ek_EduCenter
        ORDER BY edc_SortOrder ASC, edc_Idx ASC
    """)

    if not campuses:
        # 2026-12-22: MS-SQL 로그인 거부(2026-11-23~)로 캠퍼스 칸이 한 달간 비어 있었음 → DB가 안 되면 고정 정보로 표시
        return templates.TemplateResponse(request, "site/campus.html", {"campuses": _fallback_campuses()})

    # 각 캠퍼스에 사진 목록 추가
    for c in campuses:
        photos = execute_query(
            "SELECT * FROM ek_CampusPhoto WHERE edc_idx = ? ORDER BY sort_order ASC, photo_id ASC",
            (c["edc_Idx"],)
        )
        c["photos"] = [p for p in photos if p.get("file_path") not in _HIDDEN_CAMPUS_PHOTOS]

    return templates.TemplateResponse(request, "site/campus.html", {"campuses": campuses})


# 초상권 동의가 없는 사진(2026-12-22 원장) — DB에 남아 있어도 표시하지 않는다
_HIDDEN_CAMPUS_PHOTOS = {"static/site/images/campus/sunbu_10_book_publish.jpg"}

_CAMPUS_HOURS = "월~금 14:00-21:00 · 토 10:30-16:00"
_NAVER_BOOKING = "https://booking.naver.com/booking/13/bizes/535076"
_KAKAO_CHAT = "http://pf.kakao.com/_xgnxoUj/chat"
_SUNBU_PHOTOS = [
    ("sunbu_01_entrance.jpg", "선부 캠퍼스 입구 외관"), ("sunbu_02_space_full.jpg", "선부 캠퍼스 전체 공간"),
    ("sunbu_03_space_class.jpg", "수업 풍경"), ("sunbu_04_kevin_sign.jpg", "KEVIN 간판"),
    ("sunbu_05_group_class.jpg", "그룹 수업"), ("sunbu_06_robot_build.jpg", "로봇 제작 수업"),
    ("sunbu_07_class_wide.jpg", "수업 전경"), ("sunbu_08_app_dev.jpg", "앱 개발 1:1 수업"),
    ("sunbu_09_robot_award.jpg", "88-Robot Award 대상 수상"), ("sunbu_11_coding_study.jpg", "코딩 수업"),
    ("sunbu_12_science_fest.jpg", "안산 사이언스밸리 과학축제"),
]
_CHOJI_PHOTOS = [
    ("choji_lobby_01.jpg", "초지 캠퍼스 로비"), ("choji_lobby_02.jpg", "초지 캠퍼스 상담실"),
    ("choji_class_01.jpg", "초지 캠퍼스 수업 풍경"), ("choji_class_02.jpg", "초지 캠퍼스 코딩 수업"),
    ("choji_class_03.jpg", "초지 캠퍼스 학생 실습"), ("choji_class_04.jpg", "초지 캠퍼스 마인크래프트 코딩"),
    ("choji_class_05.jpg", "초지 캠퍼스 수업 진행"),
]


def _fallback_campuses() -> list[dict]:
    """DB를 못 읽을 때 쓰는 운영 중 캠퍼스 2곳 (사이트 다른 곳에 이미 공개된 주소·전화와 같은 값)."""
    def photos(items: list[tuple[str, str]]) -> list[dict]:
        return [{"file_path": f"static/site/images/campus/{f}", "alt_text": alt} for f, alt in items]
    base = {"edc_Status": "active", "edc_Hours": _CAMPUS_HOURS, "edc_Facilities": "",
            "edc_BookingLink": _NAVER_BOOKING, "edc_KakaoLink": _KAKAO_CHAT}
    return [
        {**base, "edc_Idx": 1, "edc_IsMain": 1, "edc_Name": "안산 선부 캠퍼스 (본원)",
         "edc_Address": "안산시 단원구 선부로 183 화성프라자 8층", "edc_Phone": "0507-1307-9398",
         "photos": photos(_SUNBU_PHOTOS)},
        {**base, "edc_Idx": 2, "edc_IsMain": 0, "edc_Name": "안산 초지 캠퍼스",
         "edc_Address": "안산시 단원구 초지로 118, 대일타운 4층", "edc_Phone": "0507-1396-6533",
         "photos": photos(_CHOJI_PHOTOS)},
    ]
