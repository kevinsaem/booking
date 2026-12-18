# app/services/curriculum.py
# 커리큘럼 페이지 데이터 — /curriculum (대문) + /curriculum/{slug} (과목 53장)
# 2026-12-18 원장 결정:
#   - 흐름: 기초과정(여러 분야 언어·도구 익히기) → 세미프로젝트 → 프로젝트 (+ 경험 나누기, 다시 만날 약속)
#   - 과목 = 실제 수업 기록이 있는 교재 + 원장 추가(커서·라즈베리파이·노션/블로그 포트폴리오). 자격증(ITQ·SW코딩자격) 제외
#   - 학년은 큰 묶음 3개만, 수강 인원 숫자 X → '인기' 배지(게임웹 수업 기록 수강생 30명 이상)
#   - 청소년 중심 + AI 과목만 성인 1:1 안내 한 줄 / AI 과목은 '학원 계정으로, 멘토 지도 아래 사용'
#   - 상단 대메뉴 X, 공통 푸터 EDUCATION + 청소년 페이지에서 연결
# 교재명은 관리자 교재 목록 그대로. 학생 출판 도서는 제목·출판처만(실명 X).
from __future__ import annotations

import json
from typing import Optional

from app.services.curriculum_content_a import CONTENT_A
from app.services.curriculum_content_b import CONTENT_B
from app.services.curriculum_content_c import CONTENT_C
from app.services.curriculum_content_d import CONTENT_D

SITE = "https://www.kevinsaem.com"
ACADEMY = "케빈샘AI코딩학원"

AGE = {"low": "초등 저학년부터", "high": "초등 고학년부터", "mid": "중등부터"}

# (key, 분야 이름, 한 줄 설명, [(slug, 이름, 영문, 로고파일 or None, 글자타일, 학년묶음, [교재명])])
CATEGORIES = [
    ("ai", "AI 활용 · AI 에이전트", "생성형 AI와 AI 에이전트를 '도구'로 쓰는 법. 먼저 생각하고, 맡기고, 결과를 가려내는 힘을 기릅니다.", [
        ("chatgpt", "ChatGPT", "ChatGPT", "chatgpt", None, "mid", ["chat GPT AI탐험"]),
        ("gemini", "구글 제미나이", "Google Gemini", "gemini", None, "mid", ["구글AI 재미나이"]),
        ("claude-code", "클로드 코드", "Claude Code", "claude-code", None, "mid", ["클로드 코드"]),
        ("vibe-coding", "바이브 코딩", "Vibe Coding", None, "VC", "mid", ["바이브 코딩"]),
        ("cursor", "커서", "Cursor", None, "Cu", "mid", []),
        ("ai-agent", "AI 에이전트 · LLM API", "AI Agent · LLM API", "ai-agent", None, "mid", ["[부록 4] LLM API Call", "[부록 3] Ollama (Local LLM)"]),
        ("n8n", "n8n AI 자동화", "n8n", "n8n", None, "mid", ["n8n"]),
        ("meshy", "AI 3D 모델링", "Meshy AI", None, "3D", "mid", ["Meshy AI 3D 모델링"]),
        ("ai-creative", "AI 창작 (웹툰·음악·영상)", "AI Creative", None, "AI", "mid", ["AI로 웹툰만들기", "AI로 케이팝뮤직 만들기", "인공지능영상제작 Vrew", "AI보이스 타이캐스트"]),
    ]),
    ("game", "게임 개발 · 메타버스", "직접 만든 게임을 친구들이 플레이하는 경험. 블록 게임부터 실제 게임 엔진까지.", [
        ("roblox", "로블록스 스튜디오", "Roblox Studio · Lua", "roblox", None, "high", ["로블록스 메타버스 코딩", "상상을 실현하는 로블록스 게임만들기", "로블록스_스튜디오", "AI를 활용한 로블록스 뮤직비디오 만들기"]),
        ("unity", "유니티", "Unity · C#", "unity", None, "high", ["유니티2D게임제작", "유니티교과서(개정)"]),
        ("unreal", "언리얼 엔진", "Unreal Engine", "unreal", None, "mid", ["언니얼엔진&C"]),
        ("godot", "고도 엔진", "Godot Engine", "godot", None, "mid", ["Godot Engine으로 게임 만들기"]),
        ("minecraft", "마인크래프트 에듀", "Minecraft Education", None, "MC", "low", ["마인크래프트에듀", "마인크래프트 무비 만들기"]),
        ("maplestory-worlds", "메이플스토리 월드", "MapleStory Worlds", None, "MW", "high", ["헬로메이플"]),
        ("python-game", "파이썬 게임 만들기", "Python · Pygame", "python", None, "high", ["파이썬_게임만들기", "파이썬게임개발[입문편 책]", "Do it! 게임 10개 만들며 배우는 파이썬"]),
    ]),
    ("app", "앱 개발", "스마트폰에서 실제로 돌아가는 앱. 블록으로 시작해 스토어 출시까지.", [
        ("app-inventor", "앱 인벤터", "MIT App Inventor", None, "AI2", "high", ["앱인벤터/안드로인드 앱개발", "앱메이킹_앱인벤터"]),
        ("flutter", "플러터", "Flutter · Dart", "flutter", None, "mid", ["플러터 앱개발"]),
        ("android", "안드로이드 스튜디오", "Android Studio · Kotlin · Java", "android", None, "mid", ["중딩을 위한 안드로이드스튜디오 코틀린", "자바 for 안드로이드 앱 프로그래밍"]),
        ("firebase", "파이어베이스", "Firebase", "firebase", None, "mid", ["파이어베이스"]),
    ]),
    ("web", "웹 개발", "누구나 주소로 들어와 쓰는 웹사이트와 웹서비스.", [
        ("html-css", "HTML · CSS", "HTML5 · CSS3", "html-css", None, "high", ["HTML5+CSS3", "웹사이트 만들기 (HTML/CSS)", "블로그 만들기"]),
        ("javascript", "자바스크립트", "JavaScript · jQuery", "javascript", None, "mid", ["자바스크립트+제이쿼리입문", "HTML+CSS+자바스크립트"]),
        ("react", "리액트", "React", "react", None, "mid", ["리액트를 다루는 기술"]),
        ("threejs", "Three.js 3D 웹", "Three.js", "threejs", None, "mid", ["Three.js"]),
        ("backend", "서버 · 데이터베이스", "Spring · MySQL", "backend", None, "mid", []),
    ]),
    ("lang", "프로그래밍 언어", "도구 뒤에 있는 원리. 정보 과목과 진로를 위한 언어 공부.", [
        ("python", "파이썬", "Python", "python", None, "high", ["파이썬기초(블로그)", "똑똑한 파이썬", "파이썬과 40개의 작품들", "[혼공파] 파이썬", "파이썬_문제풀이100", "파이썬 모두의 데이터 분석"]),
        ("c-language", "C언어", "C", "c-language", None, "mid", ["자기주도 C언어프로그래밍", "C언어 기초", "실무자를 위한 C언어 100제", "C언어 Window프로그래밍"]),
        ("cpp", "C++", "C++", "cpp", None, "mid", ["C++ MFC윈도우 프로그래밍"]),
        ("csharp", "C#", "C#", "csharp", None, "mid", ["이것이 C#이다", "C#기초"]),
        ("java", "자바", "Java", "java", None, "mid", ["자바기초"]),
        ("processing", "프로세싱", "Processing", "processing", None, "high", ["프로세싱", "코딩의 시작은 프로세싱으로"]),
        ("git", "Git · GitHub", "Git · GitHub", "git", None, "mid", ["Git 설치 및 사용법 익히기"]),
    ]),
    ("maker", "피지컬 코딩 · 메이커", "코드가 화면 밖으로 나와 실제로 움직이는 경험.", [
        ("arduino", "아두이노", "Arduino", "arduino", None, "high", ["아두이노", "Do It! 아두이노입문", "아두이노 자동차의 모든 것"]),
        ("microbit", "마이크로비트", "micro:bit", "microbit", None, "high", ["마이크로비트 피지컬 컴퓨팅", "레트로 아케이드 코딩(마이크로비트)", "파이썬_마이크로비트"]),
        ("raspberrypi", "라즈베리파이", "Raspberry Pi", "raspberrypi", None, "mid", []),
        ("3d-printing", "3D 프린팅", "Fusion 360 · 3D Pen", "3d-printing", None, "high", ["Fusion360으로 디자인하는 나만의 굿즈 3D프린팅", "3D펜 메이커"]),
    ]),
    ("design", "3D 모델링 · 디자인", "게임 캐릭터, 굿즈, 포스터까지 직접 디자인.", [
        ("tinkercad", "팅커캐드", "Tinkercad", "tinkercad", None, "high", ["3D모델링기초_팅커캐드"]),
        ("blender", "블렌더", "Blender", "blender", None, "mid", ["블렌더 기초", "블랜더 모델링 실습"]),
        ("nomad-sculpt", "노마드 스컬프트", "Nomad Sculpt", None, "NS", "high", []),
        ("canva", "캔바", "Canva", "canva", None, "high", ["캔바로 자기만의 디자인 만들기", "디지털 컨텐츠(캔바+캡컷)"]),
        ("photoshop", "포토샵 · 포토피아", "Photoshop · Photopea", "photoshop", None, "high", ["포토샵", "포토피아_귀여운이모티콘만들기"]),
        ("animation", "애니메이션", "Pivot Animator · Animate", None, "Ani", "high", ["피봇애니메이터", "어도비 애니메이트"]),
    ]),
    ("media", "영상 · 음악 · 콘텐츠", "만든 것을 세상에 알리는 힘. 영상, 음악, 전자책, 포트폴리오.", [
        ("capcut", "캡컷 영상편집", "CapCut", None, "CC", "high", ["CapCut 영상편집", "디지털 컨텐츠(캔바+캡컷)"]),
        ("premiere", "프리미어 · 애프터이펙트", "Premiere Pro · After Effects", "premiere", None, "mid", ["영상편집", "어도비 에프터이펙트"]),
        ("youtube", "유튜브 채널 만들기", "YouTube", "youtube", None, "high", ["유튜브 채널 만들기"]),
        ("portfolio", "노션·블로그 포트폴리오", "Notion · Blog", "portfolio", None, "high", []),
        ("music", "음악 만들기", "BandLab · Song Maker", "music", None, "high", ["밴드랩", "song maker"]),
        ("book-creator", "북크리에이터", "Book Creator", None, "BC", "low", ["북크리에이터"]),
    ]),
    ("starter", "코딩 첫걸음 (블록 코딩)", "마우스로 블록을 끼워 맞추며 시작하는 코딩. 초등 저학년도 시작할 수 있습니다.", [
        ("scratch", "스크래치", "Scratch", "scratch", None, "low", ["스크래치", "말랑말랑스크래치", "네모스크래치", "스크래치_게임만들기"]),
        ("entry", "엔트리", "Entry", None, "En", "low", ["엔트리게임 만들기", "엔트리기초", "엔트리_중급", "엔트리_인공지능"]),
        ("codespark", "코드스파크", "codeSpark", None, "cS", "low", ["코드스파크"]),
        ("code-org", "코드닷오알지", "Code.org", None, "</>", "low", ["코드오알지"]),
        ("7-billion-humans", "7 Billion Humans", "7 Billion Humans", None, "7B", "high", ["7 billions humans"]),
    ]),
]

# 인기 = 게임웹 수업 기록(student_game_mission_report_item) 기준 수강생 30명 이상 — 2026-12-18 집계, 숫자는 화면에 쓰지 않음
POPULAR = {"claude-code", "roblox", "entry", "codespark", "unity", "python", "tinkercad", "c-language", "chatgpt", "code-org"}

# 학생 출판 도서(지시서 4단계_4 사실 목록) — 제목·출판처만
STUDENT_BOOKS = {
    "unreal": "괜찮아 나도 언리얼엔진은 처음이야 (교보문고)",
    "processing": "괜찮아 나도 프로세싱은 처음이야 (교보문고)",
    "android": "중딩을 위한 안드로이드 스튜디오 코틀린 (교보문고)",
    "python": "기초부터 시작하는 파이썬 (부크크)",
    "nomad-sculpt": "처음 만나는 Nomad Sculpt (교보문고)",
}

ROADMAP = [
    {"k": "1단계 · 적성 찾기", "t": "기초과정", "main": True,
     "d": "게임·앱·웹·AI·로봇·3D·디자인 등 여러 분야의 언어와 도구를 교재로 하나씩 익히며 내가 좋아하는 분야를 찾습니다."},
    {"k": "2단계 · 깊이 있는 경험 쌓기", "t": "세미프로젝트", "main": True,
     "d": "정해진 주제로 작은 작품을 처음부터 끝까지 완성합니다. 따라 만들던 단계에서 스스로 바꿔 만드는 단계로 넘어갑니다."},
    {"k": "3단계 · 깊이 있는 경험 쌓기", "t": "프로젝트", "main": True,
     "d": "자기만의 아이디어로 기획부터 완성까지 독립적인 프로젝트를 만듭니다. 실패하고 다시 도전하는 경험이 포트폴리오가 됩니다."},
    {"k": "그다음 · 경험 나누기", "t": "세상에 내놓기", "main": False,
     "d": "앱·게임 출시, 웹서비스, 상품화, 책 출판, 전시. 수강생이 쓴 책 5권이 온라인 서점에서 판매되고 있습니다."},
    {"k": "졸업 후 · 다시 만날 약속", "t": "멘토로 연결", "main": False,
     "d": "졸업생은 후배들의 멘토로 활동하고, 기업 실전 프로젝트에 참여하는 산학협력 기회를 얻습니다. 창업을 꿈꾸는 졸업생에게는 자금과 멘토링을 지원합니다."},
]

COMMON_HABITS = [
    {"t": "타자 연습", "d": "한글·영어 타자를 꾸준히 연습합니다. 코딩과 AI 활용의 기본 속도를 만듭니다.", "href": "/typing"},
    {"t": "연구노트", "d": "그날 만든 것, 막힌 것, 해결한 방법을 기록합니다. 이 기록이 프로젝트와 포트폴리오의 재료가 됩니다.", "href": ""},
    {"t": "세이런", "d": "배운 내용을 아이가 직접 말로 설명하며 이해도를 확인하는 자기주도 학습 프로그램입니다.", "href": "https://game.kevinsaem.com/saylearn.html"},
    {"t": "필사 도서관", "d": "좋아하는 책을 키보드로 한 줄씩 따라 치며 한 권을 끝까지 읽는 타자 필사 프로그램입니다.", "href": "/reading"},
]

HUB_FAQ = [
    ("어떤 과목부터 시작하나요?", "상담 시 멘토가 아이와 대화하면서 적합한 분야와 시작점을 함께 찾아드립니다. 나이보다 아이의 관심사와 수준이 더 중요합니다."),
    ("코딩을 전혀 몰라도 괜찮을까요?", "전혀 문제없습니다. 대부분의 학생이 코딩 경험 제로에서 시작합니다. 마우스 클릭부터 차근차근 시작하고, 막히는 부분은 멘토가 바로 도와줍니다."),
    ("스크래치 다음엔 무엇을 배우나요? 로블록스·유니티를 배우는 게 의미 있나요?", "블록 코딩에 익숙해지면 관심 분야에 따라 로블록스(Lua)·유니티(C#) 같은 게임 엔진이나 파이썬 같은 텍스트 언어로 넘어갑니다. 게임 엔진은 실제 게임을 만드는 도구라서, 만든 작품을 친구들이 바로 플레이하며 텍스트 코딩을 자연스럽게 익힙니다."),
    ("AI 도구도 배우나요?", "네. ChatGPT·제미나이 같은 생성형 AI와 클로드 코드 같은 AI 에이전트를 도구로 씁니다. 학원 계정으로 멘토 지도 아래 사용하며, AI에게 그냥 맡기지 않고 먼저 생각하고 질문하고 AI가 낸 결과가 맞는지 가려내는 법을 배웁니다."),
    ("여러 과목을 함께 배울 수 있나요?", "개인 맞춤 수업 진도라서 아이마다 배우는 과목과 순서가 다릅니다. 기초과정에서 여러 분야를 경험한 뒤, 좋아하는 분야를 골라 세미프로젝트와 프로젝트로 깊이를 쌓습니다."),
]

_CONTENT = {**CONTENT_A, **CONTENT_B, **CONTENT_C, **CONTENT_D}


def _build() -> tuple[list, dict]:
    cats, by_slug = [], {}
    for key, name, desc, items in CATEGORIES:
        subs = []
        for slug, nm, en, logo, tile, age, books in items:
            c = _CONTENT[slug]
            s = {"slug": slug, "name": nm, "en": en, "cat_key": key, "cat_name": name,
                 "logo": f"/static/site/images/curriculum/{logo}.svg" if logo else "",
                 "tile": tile or nm[:2], "age": AGE[age], "hot": slug in POPULAR,
                 "ai": key == "ai", "books": books, "student_book": STUDENT_BOOKS.get(slug, ""), **c}
            subs.append(s)
            by_slug[slug] = s
        cats.append({"key": key, "name": name, "desc": desc, "items": subs})
    for s in by_slug.values():
        s["rel_items"] = [by_slug[r] for r in s["rel"] if r in by_slug]
    return cats, by_slug


CATS, BY_SLUG = _build()
SLUGS = list(BY_SLUG)


def get_subject(slug: str) -> Optional[dict]:
    return BY_SLUG.get(slug)


def josa(word: str, a: str, b: str) -> str:
    """받침 있으면 a(은/을/이), 없으면 b(는/를/가). 영문·숫자 끝은 발음 기준 근사."""
    ch = word.rstrip(" )").strip()[-1:]
    if not ch:
        return b
    k = ord(ch)
    if 0xAC00 <= k <= 0xD7A3:
        return a if (k - 0xAC00) % 28 else b
    return a if ch.lower() in "lmnr013678+#" else b


def page_title(s: dict) -> str:
    return f"안산 {s['kw']} 수업 · {s['age']} | 케빈샘AI코딩"


def page_description(s: dict) -> str:
    first = s["answer"].split(". ")[0].rstrip(".") + "."
    return f"{first} {s['name']}{josa(s['name'], '은', '는')} {s['use']}입니다. 기초과정 → 세미프로젝트 → 프로젝트 3단계, 개인 맞춤 수업 진도."[:160]


def _ld(obj: dict) -> str:
    # </script> 차단 — json 안의 '<' 를 이스케이프
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c")


def subject_jsonld(s: dict) -> list[str]:
    url = f"{SITE}/curriculum/{s['slug']}"
    course = {
        "@context": "https://schema.org", "@type": "Course",
        "name": f"{s['name']} 수업 ({s['en']})", "url": url,
        "description": f"{s['answer']} {s['where']}",
        "teaches": s["learn"], "educationalLevel": s["age"], "inLanguage": "ko",
        "provider": {"@type": "EducationalOrganization", "name": ACADEMY, "url": SITE},
        "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "onsite",
                              "location": {"@type": "Place", "name": f"{ACADEMY} (안산 선부동·초지동)"}},
    }
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "홈", "item": SITE + "/"},
        {"@type": "ListItem", "position": 2, "name": "커리큘럼", "item": SITE + "/curriculum"},
        {"@type": "ListItem", "position": 3, "name": f"{s['name']} 수업", "item": url}]}
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in s["faq"]]}
    return [_ld(x) for x in (course, crumbs, faq)]


def hub_jsonld() -> list[str]:
    items = {"@context": "https://schema.org", "@type": "ItemList", "name": f"{ACADEMY} 커리큘럼",
             "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}/curriculum/{slug}",
                                  "name": f"{BY_SLUG[slug]['name']} 수업"} for i, slug in enumerate(SLUGS)]}
    faq = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in HUB_FAQ]}
    return [_ld(x) for x in (items, faq)]
