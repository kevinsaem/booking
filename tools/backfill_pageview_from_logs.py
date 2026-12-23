"""빈 기간 방문 수 채우기 — 서버 접속 일지로 data/pageview.db 에 방문(view)을 넣는다.

배경(2026-12-23): 옛 MS-SQL 로그인 거부로 2026-11-23 ~ 2026-12-23 12:04 방문 기록이 비었다.
- nginx access.log 는 여러 사이트(골프·하루·부동산 등)가 같이 쓰고, 어느 사이트 요청인지 칸이 없다.
- 그래서 홈페이지 프로그램(uvicorn) 자체 기록(journalctl)과 시각·IP·주소가 맞는 줄만 우리 방문으로 본다.
- nginx 줄에서 브라우저 정보(UA)·유입 주소(referrer)를 가져와, 실시간 기록과 같은 규칙으로 봇을 뺀다.
- nginx 일지는 14일치(2026-12-09~)만 남아 있어, 그 전은 채울 수 없다(UA가 없어 봇을 못 거름).
- 채운 줄은 target='log_backfill' 로 표시 → 되돌리기: DELETE FROM page_event WHERE target='log_backfill'

사용 (서버에서, /opt/booking):
  sudo journalctl -u booking.service --since "2026-12-09" --until "2026-12-23 12:04:02" -o short-iso > /tmp/bk_journal.txt
  venv/bin/python tools/backfill_pageview_from_logs.py /tmp/bk_journal.txt            # 미리 보기(넣지 않음)
  venv/bin/python tools/backfill_pageview_from_logs.py /tmp/bk_journal.txt --apply    # 실제로 넣기
"""
from __future__ import annotations

import glob
import gzip
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services import pageview_store  # noqa: E402
from app.services.pageview_service import (  # noqa: E402
    _device_type, _parse_utm, _ref_host, is_bot, is_tracked,
)

MARK = "log_backfill"
START = "2026-12-09 00:00:00"
END = "2026-12-23 12:04:02"  # 새 기록이 시작된 홈페이지 재시작 시각 (이후는 실시간 기록이 있음)
MATCH_SECONDS = 2

_NGX = re.compile(
    r'^(\S+) \S+ \S+ \[([^\]]+)\] "(\S+) (\S+) [^"]*" (\d{3}) \S+ "((?:[^"\\]|\\.)*)" "((?:[^"\\]|\\.)*)"'
)
_UVI = re.compile(r'^(\S+) \S+ uvicorn\[\d+\]: INFO:\s+(\S+):\d+ - "(\S+) (\S+) [^"]*" (\d{3})')


def _epoch(dt: datetime) -> int:
    return int(dt.timestamp())


def load_uvicorn(path: str) -> dict:
    """홈페이지 프로그램 기록: (ip, 주소) → [시각(초)...]  (GET·200만)"""
    out: dict[tuple, list] = defaultdict(list)
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = _UVI.match(line)
            if not m or m.group(3) != "GET" or m.group(5) != "200":
                continue
            t = datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S%z")
            out[(m.group(2), m.group(4))].append(_epoch(t))
    return out


def iter_nginx(files: list[str]):
    for fn in files:
        op = gzip.open if fn.endswith(".gz") else open
        with op(fn, "rt", encoding="utf-8", errors="replace") as f:
            for line in f:
                m = _NGX.match(line)
                if m:
                    yield m


def build_rows(journal: str, nginx_files: list[str]) -> tuple[list[tuple], Counter]:
    uvi = load_uvicorn(journal)
    stats: Counter = Counter()
    rows = []
    for m in iter_nginx(nginx_files):
        ip, ts, method, raw, status, ref, ua = m.groups()
        if method != "GET" or status != "200":
            continue
        path, _, query = raw.partition("?")
        path = unquote(path).rstrip("/") or "/"
        if not is_tracked(path):
            continue
        t = datetime.strptime(ts, "%d/%b/%Y:%H:%M:%S %z")
        local = t.strftime("%Y-%m-%d %H:%M:%S")
        if not (START <= local < END):
            continue
        stats["nginx_candidates"] += 1
        times = uvi.get((ip, raw))
        e = _epoch(t)
        hit = None
        if times:
            for i, x in enumerate(times):
                if abs(x - e) <= MATCH_SECONDS:
                    hit = i
                    break
        if hit is None:
            stats["not_our_site"] += 1  # 다른 사이트 요청이거나 짝이 없음
            continue
        times.pop(hit)  # 한 번 짝지은 기록은 다시 쓰지 않음
        ref = "" if ref == "-" else ref.replace("\\x22", '"')
        ua = "" if ua == "-" else ua.replace("\\x22", '"')
        if is_bot(ua):
            stats["bot"] += 1
            continue
        utm = _parse_utm(query)
        rows.append((
            "view", path[:200], MARK, query[:500], ref[:500], _ref_host(ref)[:100],
            utm[0][:100], utm[1][:100], utm[2][:200], _device_type(ua), ua[:500], ip[:45], local,
        ))
        stats["kept"] += 1
    return rows, stats


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    journal = sys.argv[1]
    apply = "--apply" in sys.argv
    files = sorted(glob.glob("/var/log/nginx/access.log*"))
    rows, stats = build_rows(journal, files)
    print("집계:", dict(stats))
    by_day = Counter(r[12][:10] for r in rows)
    for d in sorted(by_day):
        print(" ", d, by_day[d])
    by_path = Counter(r[1] for r in rows)
    print("페이지별:", by_path.most_common(15))
    if not apply:
        print("(미리 보기 — 넣지 않음. 실제로 넣으려면 --apply)")
        return
    pageview_store.ensure_store()
    conn = sqlite3.connect(pageview_store.DB_PATH, timeout=10)
    try:
        if conn.execute("SELECT 1 FROM page_event WHERE target=? LIMIT 1", (MARK,)).fetchone():
            print("이미 채운 기록이 있어 중단합니다(중복 방지).")
            return
        conn.executemany(
            """INSERT INTO page_event (kind, path, target, query, referrer, ref_host,
                   utm_source, utm_medium, utm_campaign, device, user_agent, ip, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""", rows)
        conn.commit()
        print(f"넣음: {len(rows)}건")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
