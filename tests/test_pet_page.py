"""반려동물 인사 영상 신청 페이지 /pet · 버튼 클릭 기록 · 홈페이지 링크 — 2026-12-24.
실행: venv/bin/python -m pytest --noconftest tests/test_pet_page.py
로컬 서버가 떠 있어야 함: venv/bin/python -m uvicorn main:app --port 8591  (BASE 환경변수로 주소 변경 가능)
신청 접수·관리자는 관리자 앱(unified) tests/test_pet_greeting.py 에서 시험한다."""
from __future__ import annotations

import os

import httpx

BASE = os.getenv("BASE", "http://127.0.0.1:8591")


def test_pet_page_renders_with_seo_and_no_prototype_leftovers() -> None:
    r = httpx.get(BASE + "/pet?from=qr")
    assert r.status_code == 200
    t = r.text
    assert "<title>반려동물 인사 영상 무료 신청 | 케빈샘AI코딩학원</title>" in t
    assert '<link rel="canonical" href="https://www.kevinsaem.com/pet">' in t  # from 없는 주소
    assert 'property="og:image" content="https://www.kevinsaem.com/static/pet/og.jpg' in t
    assert "우리 집 막내의 새해 인사" in t and "우리 예쁜 아이도 만들어 보세요" in t
    assert "케빈샘 펫영상" in t
    # 시안(구글 앱스 스크립트)에서 지워야 하는 것
    assert "google.script" not in t and "<base" not in t and "미리보기 화면입니다" not in t
    assert "Google 드라이브와 시트" not in t  # 실제 저장 위치로 고침
    assert "API='/api/pet'" in t and "API+'/applications'" in t and "API+'/status'" in t
    # 하고 싶은 말 (선택, 100자) + 각색 안내 · 전송 % 표시 · 첫 화면으로 가기 (2026-12-24)
    assert 'id="wish" maxlength="100"' in t and "우리 아이가 했으면 하는 말 (선택)" in t
    assert "영상 길이와 분위기에 맞게 조금 각색될 수 있어요." in t and "wish:$('wish').value.trim()" in t
    assert 'id="prog"' in t and "upload.onprogress" in t and 'id="top"' in t and "첫 화면으로 가기" in t
    # 신청 끝: 카톡 1:1 채팅으로 이름·번호 꼭 보내기 강조 (원장 지시 2026-12-24)
    assert "꼭 해 주세요" in t and "1:1 채팅으로" in t and "문구 복사하고 1:1 채팅하기" in t
    assert "보호자: ${owner}" in t and "휴대폰: ${fmtPhone(phone)}" in t
    # 사는 곳 시·도 → 시·군 (목록은 관리자 앱 /api/pet/regions) · 예비 신청 (2026-12-24)
    assert 'id="sido"' in t and 'id="sigungu"' in t and "API+'/regions'" in t and "사는 지역(시·군)" in t
    assert 'id="waitNote"' in t and "예비로 신청하기" in t and "예비 ${waitNo}번으로 신청됐어요" in t
    # 이미 신청된 번호 → 알림 창 + 휴대폰 번호 칸으로 (2026-12-24)
    assert "완성 영상을 학원 홈페이지·유튜브·인스타그램·페이스북·블로그에 공개해요." in t  # 2026-12-25 동의 범위 확대(+홈페이지)
    assert "API+'/showcase'" in t and 'href="/pet/videos" hidden' in t and 'id="mgrid"' not in t  # 버튼만, 목록은 별도 페이지
    assert '<dialog id="dup"' in t and "이미 신청된 번호예요" in t and "휴대폰 번호 고치기" in t and "dupAlert()" in t


def test_pet_static_assets() -> None:
    for f, ctype in [("hodu-newyear.mp4", "video/mp4"), ("poster-newyear.jpg", "image/jpeg"), ("duo.webp", "image/webp"),
                     ("og.jpg", "image/jpeg"), ("qr.png", "image/png"), ("qr.svg", "image/svg")]:
        r = httpx.get(f"{BASE}/static/pet/{f}")
        assert r.status_code == 200 and r.headers["content-type"].startswith(ctype), f


def test_click_targets_accept_pet_buttons() -> None:
    from app.services import pageview_store
    assert {"kakao", "saylearn", "home"} <= set(pageview_store.CLICK_TARGETS)
    from app.services.pageview_service import LANDING_PAGES
    assert "/pet" in LANDING_PAGES


def test_home_pet_link_hidden_until_open() -> None:
    t = httpx.get(BASE + "/").text
    assert 'id="petBar"' in t and 'id="petBar" style="display:none;' in t
    assert "fetch('/api/pet/status'" in t


def test_pet_videos_page() -> None:
    """만들어 드린 영상 별도 페이지 (2026-12-25): 최신 편부터, 목록은 /api/pet/showcase, 신청 페이지로 돌아가기·신청 버튼."""
    r = httpx.get(BASE + "/pet/videos")
    assert r.status_code == 200
    t = r.text
    assert "<title>만들어 드린 영상" in t and 'rel="canonical" href="https://www.kevinsaem.com/pet/videos"' in t
    assert "fetch('/api/pet/showcase'" in t and "최신 편부터" in t and 'href="/pet"' in t and 'href="/pet#apply"' in t
    assert "youtube-nocookie.com/embed/" in t and "textContent" in t and "innerHTML=it" not in t
