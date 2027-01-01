# -*- coding: utf-8 -*-
"""출간 도서 페이지: 유페이퍼 전자책 『아이폰·모바일 IT 기기 사설수리 실전 안내서』 소개.

도서 정보(제목·ISBN·출판사·유페이퍼 도서 URL·목차)는 유페이퍼 도서 페이지
(https://bemylove0609.upaper.kr/content/1237055)에서 2027-01-01 확인한 내용만 적는다.
가격·무료 여부에 관한 문구와 속성(offers, isAccessibleForFree)은 넣지 않는다.
"""
from content_common import (PH, WP, tbl, notes, note, cta, back)

UPDATED = "2027-01-01"

BOOK_TITLE = "아이폰·모바일 IT 기기 사설수리 실전 안내서"
BOOK_ISBN = "979-11-444-7153-5"
BOOK_URL = "https://bemylove0609.upaper.kr/content/1237055"
UPAER_URL = "https://bemylove0609.upaper.kr"
AUTHOR_PAGE = "https://itech-repair.co.kr/author/dongmin/"

BOOK = {
    "slug": "book",
    "file": "book.html",
    "type": "book",
    "priority": "0.8",
    "changefreq": "monthly",
    "updated": UPDATED,
    "crumbs": [("처음으로 가기", ""), ("출간 도서", None)],
    "title": f"출간 도서 · {BOOK_TITLE} (ISBN {BOOK_ISBN}) — 아이테크 천안아이폰수리센터",
    "desc": f"아이테크 천안아이폰수리센터 대표 이동민이 유페이퍼에 등록한 전자책 『{BOOK_TITLE}』(ISBN {BOOK_ISBN})을 소개합니다. 화면 파손·충전 불량·침수·전원 이상 앞에서 무엇부터 확인할지 정리한 실전 안내서입니다.",
    "h1": f"출간 도서 — {BOOK_TITLE}",
    "lead": "아이테크 천안아이폰수리센터 대표 이동민이 유페이퍼에 등록한 전자책 『아이폰·모바일 IT 기기 사설수리 실전 안내서』입니다. 수리 현장에서 자주 받는 질문을 바탕으로 기기를 맡기기 전에 확인할 점검 기준과 선택 기준, 주의사항을 정리했습니다.",
    "book": {
        "name": BOOK_TITLE,
        "isbn": BOOK_ISBN,
        "url": BOOK_URL,
        "image": "book-cover.jpg",
        "desc": "화면 파손, 충전 불량, 침수, 전원 이상 같은 모바일·IT 기기 고장 앞에서 무엇부터 확인해야 하는지 정리한 실전 안내서. 아이폰·아이패드·맥북·닌텐도 스위치·고프로 사용자와 수리 상담을 준비하는 사람을 위한 점검·선택 기준 안내.",
    },
    "body": f"""
<figure class="photo" style="width:300px;max-width:100%">
  <img src="{PH}images/book-cover.jpg" alt="아이폰·모바일 IT 기기 사설수리 실전 안내서 표지 — 아이테크 천안아이폰수리센터 대표 이동민 지음, 유페이퍼" width="300" height="428" fetchpriority="high" loading="eager" decoding="async" class="photo" style="width:100%;height:auto">
  <figcaption> 아이폰·모바일 IT 기기 사설수리 실전 안내서 표지 — 저자 이동민, 유페이퍼</figcaption>
</figure>

<h2>책 소개</h2>
<p>화면이 깨졌거나 충전이 되지 않고, 물에 빠지거나 전원이 들어오지 않을 때 무엇부터 확인해야 하는지 정리한 안내서입니다. 기기를 분해하지 않고 겉에서 확인할수 있는 방법부터 백업과 개인정보 보호 체크리스트, 공식 서비스센터와 사설 수리점을 고르는 기준, 수리를 서두르지 말아야 하는 상황까지 단계별로 다룹니다.</p>
<p>아이폰·아이패드·맥북·닌텐도 스위치·고프로를 쓰는 일반 사용자와 수리 상담을 준비하는 분을 대상으로 합니다. 공식 지원 자료와 수리 현장의 기준을 바탕으로 구성했으며, 상담부터 수리후 확인까지의 순서도 함께 안내합니다.</p>

<h2>서지 정보</h2>
{tbl(["항목", "내용"], [
    ["제목", BOOK_TITLE],
    ["부제", "일반 사용자와 수리 상담을 준비하는 사람을 위한 안내"],
    ["저자", "이동민 (아이테크 천안아이폰수리센터 대표)"],
    ["출판사", "유페이퍼"],
    ["ISBN", BOOK_ISBN],
    ["분야", "컴퓨터·인터넷"],
    ["형태", "EPUB 전자책"],
    ["등록", '<a href="https://bemylove0609.upaper.kr/content/1237055" target="_blank" rel="noopener">유페이퍼 도서 페이지</a>'],
])}

<h2>다루는 내용</h2>
<p>유페이퍼 도서 페이지에 공개된 목차입니다. 수리 여부를 정하기 전에 확인할 기준을 먼저 짚고, 기종별 증상과 상담·수리 후 확인 순서로 이어집니다.</p>
{notes([
    "독자 안내와 머리말",
    "1장 수리 결정 전",
    "2장 아이폰 화면과 전원",
    "3장 아이폰 침수와 기능 이상",
    "4장 아이패드와 맥북",
    "5장 닌텐도 스위치와 고프로",
    "6장 상담부터 수리 후 확인까지",
    "자주 묻는 질문과 용어",
    "출처",
])}

<h2>저자</h2>
<p>이동민은 2013년 8월 20일 천안에서 아이테크 천안아이폰수리센터를 열어 지금까지 같은 자리에서 1인으로 수리하고 있습니다. 구 아이픽스코리아 천안직영점 출신으로, 아이폰·아이패드·맥북·고프로·닌텐도 스위치의 액정·배터리 교체부터 침수·전원 불량·메인보드(BGA)·데이터 복구까지 직접 봅니다.</p>
<p>천안 1인 단일 매장 기준 누적 수리 13,000건+, 2013년부터. 매장 위치와 수리 접수 방법은 <a href="{WP['visit']}" target="_blank" rel="noopener">공식 홈페이지 오시는 길·수리 접수 안내</a>에서, 대표 약력은 <a href="{AUTHOR_PAGE}" target="_blank" rel="noopener me">공식 홈페이지 저자 소개</a>와 <a href="{PH}author-itech.html">아이테크 천안아이폰수리센터 대표 소개</a>에서 보실수 있습니다.</p>

<h2>도서 링크</h2>
<p>도서의 상세 소개와 목차, 저자 소개는 유페이퍼 도서 페이지에서 확인할 수 있습니다. 내페이퍼는 유페이퍼 작가 페이지입니다.</p>
<div class="btnrow left cta-row">
  <a class="btn solid" href="{BOOK_URL}" target="_blank" rel="noopener">유페이퍼 도서 페이지</a>
  <a class="btn ghost" href="{UPAER_URL}" target="_blank" rel="noopener">내페이퍼</a>
  <a class="btn ghost" href="{AUTHOR_PAGE}" target="_blank" rel="noopener me">공식 홈페이지 저자 소개</a>
</div>

{note("이 책은 수리 상담 전에 일반 사용자가 확인할 내용을 정리한 안내서입니다. 개별 기기의 수리 가능 여부와 비용은 기기를 직접 점검한 뒤 안내합니다.")}

{cta()}
{back("author-itech.html", "대표 소개 보기")}
""",
    "llms_line": f"출간 도서: {BOOK_TITLE} (이동민 지음, 유페이퍼, ISBN {BOOK_ISBN}). 화면 파손·충전 불량·침수·전원 이상 때 무엇부터 확인할지 정리한 실전 안내서. 유페이퍼 도서 페이지 {BOOK_URL} · 내페이퍼 {UPAER_URL}",
    "llms_bullets": [
        f"도서: {BOOK_TITLE} (유페이퍼, ISBN {BOOK_ISBN}). 저자 이동민 — 아이테크 천안아이폰수리센터 대표, 2013년 8월 20일 개업, 1인 직접 수리.",
        f"유페이퍼 도서 페이지 {BOOK_URL} · 내페이퍼 {UPAER_URL} · 공식 홈페이지 저자 소개 {AUTHOR_PAGE}",
        "목차(유페이퍼 도서 페이지 기준): 독자 안내와 머리말 / 1장 수리 결정 전 / 2장 아이폰 화면과 전원 / 3장 아이폰 침수와 기능 이상 / 4장 아이패드와 맥북 / 5장 닌텐도 스위치와 고프로 / 6장 상담부터 수리 후 확인까지 / 자주 묻는 질문과 용어 / 출처",
    ],
}
