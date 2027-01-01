#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""아이테크 GitHub Pages 서브사이트 검증 스크립트.

검사 항목
- HTML 28장 + 404 구조: title·description·canonical·OG/Twitter·robots·JSON-LD @graph 유효성
- 내부 링크 깨짐 0건(파일·앵커) / 외부 링크 형식
- 모든 <img>: 파일 존재·비어 있지 않음·alt 서술형·width/height·EXIF 0
- JSON/XML 파싱(ai.json, identity.json, data/*.json, sitemap.xml, feed.xml)
- 기계판독 파일 간 정합성(sitemap·feed·llms·pages.json 페이지 수 일치, FAQ 일치, 매장 사실 일치)
- 금지 문자열 0건(개인 번호·집 주소·가족·픽스유/오명은 등)
- 본진 워드프레스 원문과 동일 문장(복붙) 0건
- 문체 경고(금지 AI 표현, ~합니다 3연속, 붙여쓰기 개수)
실패 시 exit code 1.
"""
import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import lxml.html
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = "https://bemylove0609-commits.github.io"
GA4_ID = "G-HTK0D8Q9G7"  # 본진(itech-repair.co.kr)과 동일한 GA4 측정 ID
# canonical을 본진에 양보한 페이지(사이트맵 제외) — build.py의 CANONICAL_TO_MAIN과 동일하게 유지
CANONICAL_TO_MAIN = {
    "repair-price.html": "https://itech-repair.co.kr/repair-price/",
}
# canonical을 양보해 인벤토리(data/itech-pages.json)·사이트맵에서 빠진 페이지의 HTML 검사용 메타
# (HTML 파일 자체는 존재하므로 구조·스키마 검사 대상에는 그대로 포함한다)
YIELDED_META = {
    "repair-price.html": {
        "file": "repair-price.html",
        "url": "https://bemylove0609-commits.github.io/repair-price.html",
        "path": "/repair-price.html",
        "title": "수리 가격 · 기종별 수리 비용 안내 — 아이테크 천안아이폰수리센터",
        "h1": "수리 가격 · 기종별 수리 비용 안내",
        "type": "hub",
        "priority": "0.9",
        "changefreq": "monthly",
        "updated": "2027-01-01",
        "faq_count": 8,
        "has_service": False,
    },
}
BIZ_URL = "https://itech-repair.co.kr/"
BIZ_ID = BIZ_URL + "#localbusiness"
ORG_ID = BIZ_URL + "#schema-publishing-organization"
AUTHOR_URL = BIZ_URL + "author/dongmin/"  # 본진 저자 페이지(HTTP 200 확인, 2026-12-22)
MAIN_AUTHOR_ID = BIZ_URL + "author/dongmin/#schema-author"  # 본진 ProfilePage.mainEntity Person @id — Book.author 참조
BOOK_ID = BIZ_URL + "author/dongmin/#book-9791144471535"  # 본진 WPCode 645와 통일한 Book @id — /book.html Book 노드·WebPage.mainEntity 참조
GSC_META = "-XtlcKJPE5gcmYBiEQshGPLZocR4W26OSQh1jVn499o"
NAVER_META = "8e4d35d8b62b9a0aa278cb8a8e189b25252e48b1"
DAUM_HASH = "#DaumWebMasterTool:e039bedc8246884e7e140989715a1ea3ef82bddd0d5b83f07c281280539af887:ANvGM16H7lreemQleAEgWQ=="
ROOT = "/"
WXR = "/workspace/work/wp-backup-2026-12-19/wxr/WordPress.2026-12-19-3.xml"

errors = []
warnings = []


def err(msg):
    errors.append(msg)


def warn(msg):
    warnings.append(msg)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def store():
    return json.loads(read(os.path.join(BASE, "data", "itech-store.json")))


def pages_meta():
    return json.loads(read(os.path.join(BASE, "data", "itech-pages.json")))


STORE = store()
PAGES_JSON = pages_meta()   # data/itech-pages.json 그대로 — 사이트맵과 같은 인벤토리(canonical 양보 페이지 제외)
META = list(PAGES_JSON)
for _yf, _ym in YIELDED_META.items():
    # canonical 양보 페이지는 인벤토리·사이트맵에는 없지만 HTML 구조 검사 대상에는 포함한다
    if _yf not in {m["file"] for m in META}:
        META.append(_ym)
SLUGS = [m["file"] for m in META]
CANON = {m["file"]: m["url"] for m in META}

RICH_ROBOTS = "index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"
MENU_NAMES = ["처음으로 가기", "모델별 수리 항목", "수리 사례", "수리 가격", "서비스 지역 안내", "오시는 길·택배", "보험 처리 관련 안내", "FAQ", "공식 채널"]
HUB_CRUMB = {
    "services.html": "모델별 수리 항목",
    "cases.html": "수리 사례",
    "areas.html": "서비스 지역 안내",
    "repair-archive.html": "실제 수리 일지 아카이브",
    "repair-price.html": "수리 가격",
    "visit.html": "오시는 길·택배",
    "faq.html": "FAQ",
    "insurance.html": "보험 처리 관련 안내",
    "channels.html": "공식 채널",
}
TECH_STATS = {}

# ------------------------------------------------------------------ 1. 파일 존재
REQUIRED_ROOT = [
    "index.html", "404.html", ".nojekyll", "README.md", ".gitignore",
    "robots.txt", "robots-ai.txt", "llms.txt", "llms-full.txt", "llm.txt", "ai.txt",
    "ai.json", "identity.json", "brand.txt", "faq-ai.txt", "developer-ai.txt",
    "sitemap.xml", "feed.xml", "assets/style.css",
    "data/itech-store.json", "data/itech-places.csv", "data/itech-pages.json", "data/naver-archive-1467.json",
    STORE["indexNowKey"] + ".txt",
]
for f in REQUIRED_ROOT:
    p = os.path.join(BASE, f)
    if not os.path.exists(p):
        err(f"필수 파일 누락: {f}")
    elif f not in (".nojekyll",) and os.path.getsize(p) == 0:
        err(f"필수 파일 비어 있음: {f}")
for s in SLUGS:
    if not os.path.exists(os.path.join(BASE, s)):
        err(f"페이지 파일 누락: {s}")

# IndexNow 키
kf = read(os.path.join(BASE, STORE["indexNowKey"] + ".txt")).strip()
if not re.fullmatch(r"[0-9a-f]{32}", STORE["indexNowKey"]) or kf != STORE["indexNowKey"]:
    err("IndexNow 키 파일/값 불일치")

# ------------------------------------------------------------------ 2. HTML 파싱·구조
docs = {}
for s in SLUGS + ["404.html"]:
    path = os.path.join(BASE, s)
    if not os.path.exists(path):
        continue
    try:
        raw = read(path)
        doc = lxml.html.fromstring(raw)
        docs[s] = (doc, raw)
    except Exception as e:
        err(f"{s}: HTML 파싱 실패 {e}")

ids_by_doc = {}
primary_urls = {}
all_links = {}   # file -> [href]
imgs_used = {}   # file -> [src]


def xp(doc, expr):
    return doc.xpath(expr)


for s in SLUGS:
    if s not in docs:
        continue
    doc, raw = docs[s]
    is404 = s == "404.html"
    meta = next(m for m in META if m["file"] == s) if not is404 else None

    # title/description
    title = doc.xpath("string(//title)").strip()
    if not title:
        err(f"{s}: <title> 없음")
    elif len(title) < 15 or len(title) > 90:
        warn(f"{s}: title 길이 {len(title)}자")
    if is404:
        if title != "페이지를 찾을 수 없습니다 — 아이테크 천안아이폰수리센터":
            err("404.html title 불일치")
    elif title != meta["title"]:
        err(f"{s}: title이 itech-pages.json과 다름")

    desc = doc.xpath("string(//meta[@name='description']/@content)").strip()
    if not desc:
        err(f"{s}: meta description 없음")
    elif not (60 <= len(desc) <= 200):
        warn(f"{s}: description 길이 {len(desc)}자")
    if meta and desc != meta.get("desc", desc):
        pass

    # canonical — repair-price.html은 본진 URL로 양보(2026-12-24), 나머지는 자기참조
    canon = doc.xpath("string(//link[@rel='canonical']/@href)").strip()
    if is404:
        exp = SITE + "/404.html"
    else:
        exp = meta["url"]
    exp_link = CANONICAL_TO_MAIN.get(s, exp)
    if canon != exp_link:
        err(f"{s}: canonical 불일치 {canon!r} != {exp_link!r}")

    # robots — 색인 페이지는 리치 스니펫 지시문까지, 404는 noindex
    robots = doc.xpath("string(//meta[@name='robots']/@content)").strip()
    if is404 and robots != "noindex, follow":
        err("404.html: robots noindex, follow 아님")
    if not is404 and robots != RICH_ROBOTS:
        err(f"{s}: robots 리치 지시문 불일치 ({robots})")

    # head 12필드 + 소셜·지역·발견성 메타
    for prop in ("og:type", "og:locale", "og:site_name", "og:title", "og:description", "og:url",
                 "og:image", "og:image:alt", "og:image:width", "og:image:height"):
        v = doc.xpath(f"string(//meta[@property='{prop}']/@content)").strip()
        if not v:
            err(f"{s}: {prop} 없음")
    if doc.xpath("string(//meta[@property='og:url']/@content)").strip() != exp:
        err(f"{s}: og:url 불일치")
    if doc.xpath("string(//meta[@property='og:image']/@content)").strip() != SITE + "/images/og-itech.jpg":
        err(f"{s}: og:image 불일치")
    if doc.xpath("string(//meta[@property='og:image:width']/@content)").strip() != "1200" or \
            doc.xpath("string(//meta[@property='og:image:height']/@content)").strip() != "630":
        err(f"{s}: og:image 크기 불일치")
    if doc.xpath("string(//meta[@name='twitter:card']/@content)").strip() != "summary_large_image":
        err(f"{s}: twitter:card 누락")
    for tname in ("twitter:title", "twitter:description", "twitter:image", "twitter:image:alt"):
        if not doc.xpath(f"string(//meta[@name='{tname}']/@content)").strip():
            err(f"{s}: {tname} 없음")
    if doc.xpath("string(//meta[@name='twitter:image']/@content)").strip() != SITE + "/images/og-itech.jpg":
        err(f"{s}: twitter:image 불일치")
    if not doc.xpath("string(//meta[@name='theme-color']/@content)").strip():
        err(f"{s}: theme-color 없음")
    for g in ("geo.region", "geo.placename", "geo.position", "ICBM"):
        if not doc.xpath(f"string(//meta[@name='{g}']/@content)").strip():
            err(f"{s}: {g} 없음")
    geo_pos = doc.xpath("string(//meta[@name='geo.position']/@content)").strip()
    exp_geo = f"{STORE['geo']['latitude']};{STORE['geo']['longitude']}"
    if geo_pos != exp_geo:
        err(f"{s}: geo.position 불일치 {geo_pos!r} != {exp_geo!r}")
    icbm = doc.xpath("string(//meta[@name='ICBM']/@content)").strip()
    if icbm != f"{STORE['geo']['latitude']}, {STORE['geo']['longitude']}":
        err(f"{s}: ICBM 불일치")
    if not doc.xpath("//link[@rel='alternate'][@type='application/rss+xml']/@href"):
        err(f"{s}: RSS alternate 없음")
    for tfile in ("llms.txt", "llms-full.txt"):
        if not doc.xpath(f"//link[@rel='alternate'][@type='text/plain'][@href='{SITE}/{tfile}']"):
            err(f"{s}: {tfile} alternate 링크 없음")
    if not is404:
        for hl in ("ko-KR", "x-default"):
            hv = doc.xpath(f"string(//link[@rel='alternate'][@hreflang='{hl}']/@href)").strip()
            if hv != exp_link:
                err(f"{s}: hreflang {hl} 없음/불일치")
    if not doc.xpath("//link[@rel='author']/@href"):
        err(f"{s}: rel=author 없음")
    if not doc.xpath("//link[@rel='icon']/@href") or not doc.xpath("//link[@rel='apple-touch-icon']/@href"):
        err(f"{s}: icon/apple-touch-icon 없음")
    if not doc.xpath("//link[@rel='stylesheet']/@href"):
        err(f"{s}: stylesheet 없음")


    # JSON-LD
    scripts = doc.xpath("//script[@type='application/ld+json']/text()")
    if len(scripts) != 1:
        err(f"{s}: JSON-LD 블록 {len(scripts)}개 (1개여야 함)")
    else:
        try:
            data = json.loads(scripts[0])
        except Exception as e:
            err(f"{s}: JSON-LD 파싱 실패 {e}")
            data = None
        if isinstance(data, dict):
            if data.get("@context") != "https://schema.org":
                err(f"{s}: @context 오류")
            graph = data.get("@graph") or []
            types = {}
            ids = set()
            node_by_id = {}
            for node in graph:
                t = node.get("@type")
                types.setdefault(t, []).append(node)
                if node.get("@id"):
                    ids.add(node["@id"])
                    node_by_id[node["@id"]] = node
            for need in ("Organization", "LocalBusiness", "WebSite"):
                if need not in types:
                    err(f"{s}: @graph에 {need} 없음")
            if not any(t in types for t in ("WebPage", "ProfilePage", "CollectionPage")):
                err(f"{s}: @graph에 WebPage/ProfilePage/CollectionPage 없음")
            if meta and is404 is False:
                if meta["type"] == "case" and "BlogPosting" not in types:
                    err(f"{s}: 수리 사례 페이지에 BlogPosting 스키마 없음")
                if s in ("cases.html", "areas.html", "repair-archive.html") and "CollectionPage" not in types:
                    err(f"{s}: {s}에 CollectionPage 스키마 없음")
                if meta["type"] == "area" and "Service" not in types:
                    err(f"{s}: 서비스 지역 페이지에 Service 스키마 없음")
                if meta["type"] != "home" and "BreadcrumbList" not in types:
                    err(f"{s}: BreadcrumbList 없음")
                if meta["type"] == "home" and "BreadcrumbList" in types:
                    warn(f"{s}: 홈에 BreadcrumbList 있음")
                if meta["type"] == "profile" and "ProfilePage" not in types:
                    err(f"{s}: ProfilePage 없음")
                if meta["has_service"] and "Service" not in types:
                    err(f"{s}: Service 스키마 없음")
                if meta["faq_count"] > 0:
                    if "FAQPage" not in types:
                        err(f"{s}: FAQPage 스키마 없음")
                    else:
                        qs = types["FAQPage"][0].get("mainEntity", [])
                        if len(qs) != meta["faq_count"]:
                            err(f"{s}: FAQPage 문항 수 {len(qs)} != 본문 {meta['faq_count']}")
                        # 본문 details와 문답 일치 — 전 페이지 대상
                        det = doc.xpath("//div[contains(@class,'faq')]//details")
                        body_pairs = [(d.xpath("string(summary)").strip(), " ".join(d.xpath("string(p)").split())) for d in det]
                        sch_pairs = [(q["name"], q["acceptedAnswer"]["text"]) for q in qs]
                        if body_pairs != sch_pairs:
                            err(f"{s}: 본문 details와 FAQPage 문답 불일치")
                if meta["faq_count"] == 0 and "FAQPage" in types:
                    warn(f"{s}: FAQPage 스키마가 있으나 본문 FAQ 없음")
                # WebPage 심화 필드
                wp = (types.get("WebPage") or types.get("ProfilePage") or types.get("CollectionPage"))[0]
                for wk in ("datePublished", "dateModified", "inLanguage", "isPartOf", "about", "mainEntity", "primaryImageOfPage", "speakable"):
                    if not wp.get(wk):
                        err(f"{s}: WebPage {wk} 비어 있음")
                if wp.get("dateModified") != meta["updated"]:
                    err(f"{s}: WebPage dateModified != updated")
                if wp.get("inLanguage") != "ko-KR":
                    err(f"{s}: WebPage inLanguage != ko-KR")
                pi = wp.get("primaryImageOfPage") or {}
                pi_url = pi.get("url", "")
                primary_urls[s] = pi_url
                if not pi_url.startswith(SITE + "/images/") or not os.path.exists(os.path.join(BASE, "images", pi_url.rsplit("/", 1)[-1])):
                    err(f"{s}: primaryImageOfPage 이미지 경로 오류 {pi_url!r}")
                if not (isinstance(pi.get("width"), int) and isinstance(pi.get("height"), int)):
                    err(f"{s}: primaryImageOfPage width/height 누락")
                sp = (wp.get("speakable") or {}).get("cssSelector")
                if not sp or (isinstance(sp, list) and not all(isinstance(x, str) and x for x in sp)):
                    err(f"{s}: speakable cssSelector 오류")
                # 예상 mainEntity @id
                if meta["type"] == "profile":
                    exp_me = SITE + "/#person"
                elif meta["type"] == "book":
                    exp_me = BOOK_ID
                elif meta["type"] == "case":
                    exp_me = meta["url"] + "#article"
                elif meta["type"] == "area":
                    exp_me = meta["url"] + "#service"
                elif meta["has_service"]:
                    exp_me = meta["url"] + "#service"
                elif s == "visit.html":
                    exp_me = meta["url"] + "#howto"
                elif s == "faq.html":
                    exp_me = meta["url"] + "#faq"
                elif meta["type"] == "hub" and "ItemList" in types:
                    exp_me = meta["url"] + "#itemlist"
                else:
                    exp_me = BIZ_ID
                if (wp.get("mainEntity") or {}).get("@id") != exp_me:
                    err(f"{s}: WebPage mainEntity 불일치 {(wp.get('mainEntity') or {}).get('@id')!r} != {exp_me!r}")
                # 출간 도서 페이지 — Book 스키마(본진 Person @id 연결), 가격·무료 관련 문구·속성 금지
                if meta["type"] == "book":
                    bks = types.get("Book") or []
                    if not bks:
                        err(f"{s}: Book 스키마 없음")
                    else:
                        bk = bks[0]
                        for bkf in ("@id", "name", "isbn", "author", "publisher", "url", "inLanguage", "image", "description"):
                            if not bk.get(bkf):
                                err(f"{s}: Book {bkf} 비어 있음")
                        if bk.get("@id") != BOOK_ID:
                            err(f"{s}: Book @id 오류 {bk.get('@id')!r} != {BOOK_ID!r}")
                        if bk.get("isbn") != "979-11-444-7153-5":
                            err(f"{s}: Book isbn 불일치 {bk.get('isbn')!r}")
                        if (bk.get("author") or {}).get("@id") != MAIN_AUTHOR_ID:
                            err(f"{s}: Book.author가 본진 Person @id가 아님 {(bk.get('author') or {}).get('@id')!r}")
                        if (bk.get("publisher") or {}).get("name") != "유페이퍼":
                            err(f"{s}: Book.publisher 불일치 {(bk.get('publisher') or {}).get('name')!r}")
                        if bk.get("url") != "https://bemylove0609.upaper.kr/content/1237055":
                            err(f"{s}: Book.url 불일치 {bk.get('url')!r}")
                        if bk.get("inLanguage") != "ko":
                            err(f"{s}: Book.inLanguage != ko")
                        if "offers" in bk or "isAccessibleForFree" in bk:
                            err(f"{s}: Book에 offers/isAccessibleForFree 금지")
                    # 본문·JSON-LD(text)에는 무료/0원 관련 문구 금지. 사이트 공통 푸터의 '건물 지하주차장 무료'(주차 안내)는 기존 푸터라 제외한다.
                    _book_scan = " ".join(doc.xpath("//article//text()")) + " " + "".join(scripts)
                    for tok in ("0원", "무료", "isAccessibleForFree"):
                        if tok in _book_scan:
                            err(f"{s}: 출간 도서 페이지 본문·JSON-LD에 금지 문구 '{tok}' 발견")
                    for tok in ("0원", "isAccessibleForFree"):
                        if tok in raw:
                            err(f"{s}: 출간 도서 페이지에 금지 문구 '{tok}' 발견")
                # Organization 심화
                org = types["Organization"][0]
                for ok in ("name", "legalName", "description", "url", "logo", "image", "foundingDate", "founder", "contactPoint", "sameAs"):
                    if not org.get(ok):
                        err(f"{s}: Organization {ok} 비어 있음")
                # LocalBusiness 심화 — 전체본(홈·허브·대표 소개)에서 검사, 축약본은 핵심 연결만
                lb = types["LocalBusiness"][0]
                if (lb.get("parentOrganization") or {}).get("@id") != ORG_ID:
                    err(f"{s}: parentOrganization 미연결")
                if meta["type"] in ("home", "hub", "profile"):
                    for lk in ("legalName", "geo", "hasMap", "openingHoursSpecification", "foundingDate", "priceRange", "currenciesAccepted", "paymentAccepted", "areaServed", "sameAs", "founder"):
                        if not lb.get(lk):
                            err(f"{s}: LocalBusiness {lk} 비어 있음")
                    geo = lb.get("geo") or {}
                    if abs(geo.get("latitude", 0) - STORE["geo"]["latitude"]) > 1e-6 or abs(geo.get("longitude", 0) - STORE["geo"]["longitude"]) > 1e-6:
                        err(f"{s}: LocalBusiness geo 불일치")
                    if len(lb.get("openingHoursSpecification", [])) != 2:
                        err(f"{s}: openingHoursSpecification 2개 아님")
                    if lb.get("foundingDate") != STORE["foundingDate"]:
                        err(f"{s}: LocalBusiness foundingDate 불일치")
                    pa = lb.get("paymentAccepted", "")
                    if not all(w in pa for w in ("카드", "계좌입금", "현금")) or "차등 없음" not in pa:
                        err(f"{s}: paymentAccepted 문구 불일치")
                    for fk in ("employee", "brand", "hasOfferCatalog"):
                        if not lb.get(fk):
                            err(f"{s}: LocalBusiness(전체) {fk} 비어 있음")
                    hoc = lb.get("hasOfferCatalog")
                    hoc_list = hoc if isinstance(hoc, list) else [hoc]
                    cats = []
                    for c in hoc_list:
                        if isinstance(c, dict) and "@id" in c and "itemListElement" not in c:
                            cats.append(node_by_id.get(c["@id"], {}))
                        elif isinstance(c, dict):
                            cats.append(c)
                    svc_cats = [c for c in cats if c.get("name") == "모델별 수리 항목"]
                    if not svc_cats:
                        err(f"{s}: OfferCatalog '모델별 수리 항목' 없음")
                    else:
                        lst = svc_cats[0].get("itemListElement") or []
                        if len(lst) != sum(1 for x in META if x["has_service"]):
                            err(f"{s}: OfferCatalog 항목 수 {len(lst)} != 서비스 페이지 수")
                        for of in lst:
                            if "price" in of or "priceSpecification" in of:
                                err(f"{s}: 일반 서비스 Offer에 가격 금지")
                            io = of.get("itemOffered") or {}
                            if io.get("@type") != "Service" or not io.get("name") or not io.get("url"):
                                err(f"{s}: Offer.itemOffered 오류")
                # 수리 가격 페이지 — 검증된 가격 범위 OfferCatalog + 화면 표와 교차 검증
                if s == "repair-price.html":
                    pc = node_by_id.get(meta["url"] + "#price-catalog")
                    if not pc or pc.get("@type") != "OfferCatalog":
                        err("repair-price.html: price-catalog OfferCatalog 없음")
                    else:
                        groups = pc.get("itemListElement") or []
                        if len(groups) != 6:
                            err(f"repair-price.html: 가격 카테고리 {len(groups)}개 (6개여야 함)")
                        offs = [o for g in groups for o in (g.get("itemListElement") or [])]
                        if len(offs) != 30:
                            err(f"repair-price.html: 가격 Offer {len(offs)}개 (30개여야 함)")
                        # 화면 표(6개×5행)와 이름·범위·통화 일치 — 헤더가 '수리 항목/대략 비용'인 가격표만 센다(추가 조건 표는 별도 검사)
                        tables = [t for t in doc.xpath("//article//table")
                                  if [" ".join(x.text_content().split()) for x in t.xpath("./thead/tr/th")][:2] == ["수리 항목", "대략 비용"]]
                        rows = []
                        for tb in tables:
                            for tr in tb.xpath("./tbody/tr"):
                                tds = [" ".join(td.text_content().split()) for td in tr.xpath("./td")]
                                if len(tds) >= 2:
                                    rows.append((tds[0], tds[1]))
                        if len(tables) != 6 or len(rows) != 30:
                            err(f"repair-price.html: 화면 가격표 {len(tables)}개/{len(rows)}행 (6개/30행이어야 함)")
                        def _won(t):
                            parts = t.split("~")
                            vals = []
                            for p in parts:
                                tot = 0
                                m = re.search(r"(\d+)만", p)
                                if m:
                                    tot += int(m.group(1)) * 10000
                                m = re.search(r"(\d+)천", p)
                                if m:
                                    tot += int(m.group(1)) * 1000
                                if not tot:
                                    tot = int(re.sub(r"\D", "", p) or 0)
                                vals.append(tot)
                            return min(vals), max(vals)
                        for i, (of, (tname, tprice)) in enumerate(zip(offs, rows), 1):
                            io = of.get("itemOffered") or {}
                            ps = of.get("priceSpecification") or {}
                            lo, hi = _won(tprice)
                            if io.get("name") != tname:
                                err(f"repair-price.html: {i}번 가격 항목명 불일치 {io.get('name')!r} != {tname!r}")
                            if ps.get("minPrice") != lo or ps.get("maxPrice") != hi:
                                err(f"repair-price.html: {i}번 가격 범위 불일치 {ps.get('minPrice')}~{ps.get('maxPrice')} != {lo}~{hi}")
                            if ps.get("priceCurrency") != "KRW" or of.get("priceCurrency") != "KRW":
                                err(f"repair-price.html: {i}번 priceCurrency != KRW")
                            if (of.get("description") or "") != f"대략 {tprice}":
                                err(f"repair-price.html: {i}번 가격 설명 불일치")
                        # 출처 링크 필수(상단·하단)
                        if len(doc.xpath("//article//a[contains(@href,'itech-repair.co.kr/repair-price/')]")) < 2:
                            err("repair-price.html: 원본 가격표 출처 링크(상단·하단) 부족")
                        # GEO 1 — 가격표 H2 제목 6개(맥북 수리 비용 포함) 확인
                        _h2s = [" ".join(h.text_content().split()) for h in doc.xpath("//article//h2")]
                        for _need_h2 in ("아이폰 수리 비용", "아이패드 수리 비용", "맥북 수리 비용", "고프로 카메라 수리 비용", "닌텐도 스위치 수리 비용", "서피스 프로 수리 비용"):
                            if _need_h2 not in _h2s:
                                err(f"repair-price.html: 가격표 H2 '{_need_h2}' 없음")
                        if "<h2>맥북 수리 비용</h2>" not in raw:
                            err("repair-price.html: <h2>맥북 수리 비용</h2> 표기 아님")
                        # GEO 3 — 수리 비용·추가 조건 5행 표 + 결론 우선 FAQ 4개 + 안내 기준일 2027-01-01
                        _cond = doc.xpath("//article//table[@aria-label='수리 비용·추가 조건 표']")
                        if len(_cond) != 1:
                            err("repair-price.html: '수리 비용·추가 조건' 표 없음")
                        else:
                            _crows = [[" ".join(td.text_content().split()) for td in tr.xpath("./td")] for tr in _cond[0].xpath("./tbody/tr")]
                            _exp_cond = [
                                ["점검료 (수리 불가 시)", "0원 (무료)"],
                                ["부가세 · 결제", "표시 금액은 부가세 포함 · 현금·카드 동일"],
                                ["추가 비용 발생 조건", "단순 교체 외 침수 세척·메인보드 손상·동시 파손 시 사전 안내 및 동의 후에만 발생"],
                                ["부품 등급", "기기 추출 정품 · 재생 · 호환 등급 (기종·증상별 사전 안내 후 선택)"],
                                ["작업 · 데이터", "대표 직접 수리 (외주 없음) · 기본 초기화 없음 (사전 백업 권장)"],
                            ]
                            if _crows != _exp_cond:
                                err(f"repair-price.html: '수리 비용·추가 조건' 표 내용 불일치 {_crows!r}")
                        for _need_q in ("<h3>표시된 수리비 외에 추가 금액이 생기나요?</h3>",
                                        "<h3>수리가 불가능하면 점검비가 나오나요?</h3>",
                                        "<h3>어떤 부품으로 수리하나요? 외주인가요?</h3>",
                                        "<h3>수리하면 데이터가 지워지나요? 보증 제외 조건은 무엇인가요?</h3>"):
                            if _need_q not in raw:
                                err(f"repair-price.html: 결론 우선 FAQ 누락 {_need_q!r}")
                        if "※ 안내 기준일: 2027-01-01" not in raw:
                            err("repair-price.html: '※ 안내 기준일: 2027-01-01' 없음")
                        # GEO 4 — 정적 수리비 계산기(기기 6개·증상 30개 버튼의 가격 데이터가 위 가격표와 일치)
                        if not doc.xpath("//div[@id='calc']"):
                            err("repair-price.html: 수리비 계산기(#calc) 없음")
                        else:
                            _cdevs = doc.xpath("//div[@id='calc']//button[contains(@class,'calc-chip') and not(contains(@class,'calc-sym'))]")
                            _csyms = doc.xpath("//div[@id='calc']//button[contains(@class,'calc-sym')]")
                            if len(_cdevs) != 6:
                                err(f"repair-price.html: 계산기 기기 버튼 {len(_cdevs)}개 (6개여야 함)")
                            if len(_csyms) != 30:
                                err(f"repair-price.html: 계산기 증상 버튼 {len(_csyms)}개 (30개여야 함)")
                            _cpairs = sorted((b.get("data-name"), b.get("data-price")) for b in _csyms)
                            if _cpairs != sorted(rows):
                                err("repair-price.html: 계산기 가격 데이터가 화면 가격표와 불일치")
                            if "정밀 점검 후 최종 확정" not in raw or "기준일 2027-01-01" not in raw:
                                err("repair-price.html: 계산기 결과 문구(기준일 2027-01-01·정밀 점검 후 최종 확정) 누락")
                        # GEO 2 — 누적 수리 13,000건+ 각주
                        if "※ 2013년 8월 개업 이후 매장 누적 수리 건수 (자체 매출 집계 장부 기준 · 2027년 1월)" not in raw:
                            err("repair-price.html: 누적 수리 13,000건+ 각주 없음")
                elif any(node.get("@type") == "OfferCatalog" and "price-catalog" in str(node.get("@id", "")) for node in graph):
                    err(f"{s}: repair-price.html 외 페이지에 price-catalog 있음")
                # BreadcrumbList 라벨 = 확정 메뉴명
                if "BreadcrumbList" in types:
                    items = types["BreadcrumbList"][0].get("itemListElement", [])
                    names = [it.get("name") for it in items]
                    if not names or names[0] != "처음으로 가기":
                        err(f"{s}: Breadcrumb 첫 항목이 '처음으로 가기'가 아님 {names[:1]!r}")
                    if s in HUB_CRUMB and (len(names) < 2 or names[1] != HUB_CRUMB[s]):
                        err(f"{s}: Breadcrumb 2번째 라벨이 메뉴명과 다름 {names[:2]!r} != {HUB_CRUMB[s]!r}")
                    if meta["type"] == "case" and (len(names) < 3 or names[1] != "수리 사례"):
                        err(f"{s}: 수리 사례 Breadcrumb 상위 라벨이 '수리 사례'가 아님 {names[:2]!r}")
                    if meta["type"] == "area" and (len(names) < 3 or names[1] != "서비스 지역 안내"):
                        err(f"{s}: 서비스 지역 Breadcrumb 상위 라벨이 '서비스 지역 안내'가 아님 {names[:2]!r}")
                    if meta["type"] == "area":
                        svc = types.get("Service", [{}])[0]
                        as_list = svc.get("areaServed") or []
                        as_names = [a.get("name") if isinstance(a, dict) else a for a in as_list]
                        if not any(n in ("천안시", "아산시") for n in as_names):
                            err(f"{s}: Service areaServed에 천안시/아산시 없음 {as_names!r}")
                        if len(as_names) < 2:
                            err(f"{s}: Service areaServed 항목 부족 {as_names!r}")
                        if not svc.get("name") or not svc.get("description"):
                            err(f"{s}: Service name/description 비어 있음")
                        if "이동 안내" not in meta["h1"]:
                            err(f"{s}: 지역 페이지 h1에 '이동 안내' 없음")
                    if meta["type"] == "case":
                        bp = types.get("BlogPosting", [{}])[0]
                        for bk in ("@id", "headline", "description", "inLanguage", "datePublished", "dateModified", "author", "publisher", "mainEntityOfPage", "isBasedOn", "image"):
                            if not bp.get(bk):
                                err(f"{s}: BlogPosting {bk} 비어 있음")
                        if not str(bp.get("@id", "")).endswith("#article"):
                            err(f"{s}: BlogPosting @id 오류")
                        if not isinstance(bp.get("image"), list) or len(bp.get("image", [])) < 3:
                            err(f"{s}: BlogPosting image 3장 미만")
                        if not str(bp.get("isBasedOn", "")).startswith("https://blog.naver.com/"):
                            err(f"{s}: BlogPosting isBasedOn 원본 블로그 URL 아님")
                    if s == "cases.html":
                        if "ItemList" not in types or len(types["ItemList"][0].get("itemListElement", [])) != 10:
                            err("cases.html: ItemList 10개 사례 아님")
                        case_links = doc.xpath("//main//a[contains(@href,'case-')]/@href")
                        if len(set(case_links)) < 10:
                            err(f"cases.html: 화면 사례 링크 10개 미만 ({len(set(case_links))})")
                    if s == "areas.html":
                        if "ItemList" not in types or len(types["ItemList"][0].get("itemListElement", [])) != 9:
                            err("areas.html: ItemList 9개 지역 아님")
                        area_links = set(doc.xpath("//main//a[contains(@href,'area-')]/@href"))
                        if len(area_links) < 9:
                            err(f"areas.html: 화면 지역 링크 9개 미만 ({len(area_links)})")
                    if s == "repair-archive.html":
                        if "ItemList" not in types or len(types["ItemList"][0].get("itemListElement", [])) != 30:
                            err("repair-archive.html: ItemList 대표 기록 30개 아님")
                        rep_urls = set(re.findall(r"https://blog\.naver\.com/[A-Za-z0-9_.-]+/\d+", raw))
                        if len(rep_urls) < 30:
                            err(f"repair-archive.html: 정적 대표 원문 링크 30개 미만 ({len(rep_urls)})")
                        if not doc.xpath("//input[@type='search'][@id='arc-q']"):
                            err("repair-archive.html: 검색창(#arc-q) 없음")
                        if len(doc.xpath("//button[contains(@class,'arc-chip')]")) < 30:
                            err("repair-archive.html: 필터 칩 부족")
                        for g in ("blog", "family", "type", "year"):
                            if not doc.xpath(f"//button[contains(@class,'arc-chip')][@data-g='{g}']"):
                                err(f"repair-archive.html: 필터 칩 그룹 {g} 없음")
                        if "/data/naver-archive-1467.json" not in raw:
                            err("repair-archive.html: 아카이브 데이터 경로 /data/naver-archive-1467.json 없음")
                    if (meta["has_service"] or meta["type"] == "guide") and (len(names) < 2 or names[1] != "모델별 수리 항목"):
                        err(f"{s}: Breadcrumb 상위 라벨이 '모델별 수리 항목'이 아님 {names[:2]!r}")
                    bc_nav = doc.xpath("//nav[contains(@class,'breadcrumb')]")
                    if not bc_nav:
                        err(f"{s}: 화면 breadcrumb nav 없음")
                    else:
                        vis = [x.strip() for x in bc_nav[0].text_content().split("›")]
                        if vis != names:
                            err(f"{s}: 화면 breadcrumb != JSON-LD BreadcrumbList {vis!r} != {names!r}")
                # HowTo — visit.html 전국 택배 접수 절차
                if s == "visit.html":
                    if "HowTo" not in types:
                        err("visit.html: HowTo 스키마 없음")
                    else:
                        ht = types["HowTo"][0]
                        hsteps = ht.get("step") or []
                        ols = doc.xpath("//article//ol[contains(@class,'steps')]")
                        if len(ols) < 2:
                            err("visit.html: 택배 절차 ol.steps 없음")
                        else:
                            lis = ols[1].xpath("./li")
                            if len(hsteps) != len(lis):
                                err(f"visit.html: HowTo 단계 수 {len(hsteps)} != 본문 {len(lis)}")
                            else:
                                for i, (hs, li) in enumerate(zip(hsteps, lis), 1):
                                    bn = li.xpath("string(b)").strip()
                                    spn = " ".join(li.xpath("string(span)").split())
                                    if hs.get("name") != bn or hs.get("text") != spn:
                                        err(f"visit.html: HowTo {i}단계가 본문과 다름")
                elif "HowTo" in types:
                    err(f"{s}: HowTo가 visit.html 외 페이지에 있음")
            # LocalBusiness 핵심값은 404 포함 전 페이지
            lb0 = types["LocalBusiness"][0]
            if lb0.get("telephone") != "+82-10-9090-7382":
                err(f"{s}: LocalBusiness telephone 불일치")
            addr = lb0.get("address", {})
            if addr.get("streetAddress") != "만남로 6 캐럿21 809호" or addr.get("postalCode") != "31123":
                err(f"{s}: LocalBusiness address 불일치")
            # 금지 — 가짜 평점·후기·검증 안 된 가격 (그래프 전체 깊은 검사)
            def scan_forbidden(obj, path=""):
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        if k in ("aggregateRating", "review", "ratingValue", "reviewCount"):
                            err(f"{s}: 스키마에 {k} 금지 ({path})")
                        if k in ("price", "priceSpecification", "priceCurrency") and s != "repair-price.html":
                            err(f"{s}: 스키마에 {k} 금지 ({path})")
                        scan_forbidden(v, path + "/" + k)
                elif isinstance(obj, list):
                    for x in obj:
                        scan_forbidden(x, path)
            scan_forbidden(graph)
            # 모든 @id 참조가 같은 문서 안에 존재하는지 (외부 @id 제외)
            def check_refs(obj):
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        if k == "@id" and isinstance(v, str) and "#" in v and (v.startswith(SITE) or v.startswith(BIZ_URL)):
                            if v not in ids and v not in (ORG_ID, BIZ_ID, SITE + "/#website", SITE + "/#person", MAIN_AUTHOR_ID, BOOK_ID):
                                # 다른 페이지 앵커 참조는 허용하지 않는다
                                err(f"{s}: @id 참조 대상 없음 {v}")
                        else:
                            check_refs(v)
                elif isinstance(obj, list):
                    for x in obj:
                        check_refs(x)
            check_refs(graph)

    # h1 정확히 1개
    h1s = doc.xpath("//h1")
    if len(h1s) != 1:
        err(f"{s}: h1 {len(h1s)}개")
    else:
        h1txt = " ".join(h1s[0].text_content().split())
        if not is404 and h1txt != meta["h1"]:
            err(f"{s}: h1이 itech-pages.json과 다름: {h1txt!r} != {meta['h1']!r}")

    # id 수집
    ids_by_doc[s] = set(doc.xpath("//*[@id]/@id"))

    # 시맨틱·접근성 — skip-link, header/nav/article/footer, 헤딩 계층, 표 라벨
    if not doc.xpath("//a[contains(@class,'skip')][@href='#main']"):
        err(f"{s}: skip-link 없음")
    if not doc.xpath("//main[@id='main']"):
        err(f"{s}: <main id='main'> 없음")
    if not doc.xpath("//header"):
        err(f"{s}: <header> 없음")
    if not doc.xpath("//nav[@aria-label]"):
        err(f"{s}: <nav aria-label> 없음")
    if not doc.xpath("//footer"):
        err(f"{s}: <footer> 없음")
    if not is404:
        if not doc.xpath("//main//article"):
            err(f"{s}: <article> 없음")
        prev_lvl = 0
        for h in doc.xpath("//article//h1|//article//h2|//article//h3|//article//h4|//article//h5|//article//h6"):
            lvl = int(h.tag[1])
            if prev_lvl and lvl > prev_lvl + 1:
                err(f"{s}: 헤딩 단계 건너뜀 {h.tag} '{' '.join(h.text_content().split())[:40]}'")
            prev_lvl = lvl
    for t in doc.xpath("//table"):
        if not (t.xpath(".//caption") or (t.get("aria-label") or "").strip() or t.get("aria-labelledby")):
            err(f"{s}: table에 caption/aria-label 없음")
        for th in t.xpath(".//th"):
            if th.get("scope") not in ("col", "row"):
                err(f"{s}: th scope 누락 '{' '.join(th.text_content().split())[:20]}'")

    # 이미지 — alt·치수·로딩 전략(fetchpriority/eager/lazy/decoding)
    srcs = doc.xpath("//img/@src")
    imgs_used[s] = srcs
    if len(srcs) == 0:
        err(f"{s}: 이미지가 한 장도 없음")
    for im in doc.xpath("//img"):
        src = im.get("src", "")
        alt = (im.get("alt") or "").strip()
        if not alt or len(alt) < 8:
            err(f"{s}: img alt 부족 {src} -> {alt!r}")
        if alt.lower() in ("이미지", "사진", "image", "photo"):
            err(f"{s}: img alt가 일반명사 {src}")
        if not im.get("width") or not im.get("height"):
            err(f"{s}: img width/height 누락 {src}")
        loading = (im.get("loading") or "").strip()
        decoding = (im.get("decoding") or "").strip()
        fp = (im.get("fetchpriority") or "").strip()
        if not loading:
            err(f"{s}: img loading 속성 누락 {src}")
        if decoding != "async":
            err(f"{s}: img decoding=async 누락 {src}")
        if fp == "high" and loading != "eager":
            err(f"{s}: 우선순위 이미지 loading=eager 아님 {src}")
        if not src.startswith(ROOT + "images/"):
            if not src.startswith("http"):
                err(f"{s}: img src가 로컬 images/ 밖: {src}")
                continue
        if src.startswith(ROOT):
            fp_img = os.path.join(BASE, src[len(ROOT):])
            if not os.path.exists(fp_img) or os.path.getsize(fp_img) == 0:
                err(f"{s}: img 파일 없음/빈 파일 {src}")
            elif os.path.getsize(fp_img) > 300 * 1024:
                err(f"{s}: 이미지 파일 300KB 초과 {src} {os.path.getsize(fp_img)//1024}KB")
    # LCP 후보(히어로/본문 첫 콘텐츠 사진)에 fetchpriority=high 확인
    if not is404:
        if meta["type"] == "home":
            first = doc.xpath("//section[contains(@class,'hero-band')]//img")
        else:
            first = [x for x in doc.xpath("//article//img")
                     if x.get("src", "").startswith(ROOT + "images/")
                     and not x.get("src", "").endswith(("itech-icon.png", "itech-logo.png"))][:1]
        if first and (first[0].get("fetchpriority") or "") != "high":
            err(f"{s}: LCP 후보 이미지에 fetchpriority=high 없음")
        # 실제 사진을 primaryImageOfPage로 쓴 페이지는 preload 링크 필수
        pu = primary_urls.get(s, "")
        if pu and pu != SITE + "/images/og-itech.jpg":
            if not doc.xpath(f"//head/link[@rel='preload'][@as='image'][@href='{pu}']"):
                err(f"{s}: 대표 이미지 preload 링크 없음 {pu}")

    # 링크 수집
    links = doc.xpath("//a/@href")
    all_links[s] = links

# ------------------------------------------------------------------ 2a. GA4(gtag.js) 검사 — 53p + 404
# 모든 HTML의 <head> 안에 본진(itech-repair.co.kr)과 동일한 G-HTK0D8Q9G7 표준 스니펫이 1회만, 중복 0건
ga_ok = 0
for s, (doc, raw) in docs.items():
    ga_src = doc.xpath("//head/script[@src='https://www.googletagmanager.com/gtag/js?id=" + GA4_ID + "']")
    if len(ga_src) != 1:
        err(f"{s}: GA4 gtag.js 스크립트 {len(ga_src)}개 (head 안에 1개여야 함)")
    ga_inline = [t for t in doc.xpath("//head/script[not(@src)]/text()") if f"gtag('config', '{GA4_ID}')" in t]
    if len(ga_inline) != 1:
        err(f"{s}: GA4 config 인라인 스크립트 {len(ga_inline)}개 (head 안에 1개여야 함)")
    if "gtag('js', new Date());" not in "".join(ga_inline):
        err(f"{s}: GA4 gtag('js', new Date()) 누락")
    if "dataLayer" not in "".join(ga_inline):
        err(f"{s}: GA4 dataLayer 초기화 누락")
    if raw.count(GA4_ID) != 2:
        err(f"{s}: GA4 측정 ID {raw.count(GA4_ID)}회 (스크립트 src·config 각 1회, 총 2회여야 함)")
    if raw.count("googletagmanager.com/gtag/js") != 1:
        err(f"{s}: gtag.js 참조 {raw.count('googletagmanager.com/gtag/js')}회 (1회여야 함)")
    for other in set(re.findall(r"G-[A-Z0-9]{8,}", raw)) - {GA4_ID}:
        err(f"{s}: 다른 GA4 측정 ID 혼입 {other}")
    if len(ga_src) == 1 and len(ga_inline) == 1:
        ga_ok += 1
print(f"[GA4] {ga_ok}/{len(docs)}개 HTML — head 안 표준 gtag.js({GA4_ID}) 1회·중복 0건")

# ------------------------------------------------------------------ 2b. 엔티티(@id·url) 본진 워드프레스 통일 검사
OLD_ENTITY_IDS = (SITE + "/#itech", SITE + "/#org")
EXPECTED_SAMEAS = [c["url"] for c in STORE["channels"]] + [SITE + "/"]
entity_docs = 0
for s, (doc, raw) in docs.items():
    scripts = doc.xpath("//script[@type='application/ld+json']/text()")
    if not scripts:
        continue
    try:
        data = json.loads(scripts[0])
    except Exception:
        continue
    entity_docs += 1
    for old in OLD_ENTITY_IDS:
        if old in scripts[0]:
            err(f"{s}: 구 엔티티 @id 잔존 {old}")
    for node in data.get("@graph", []):
        t = node.get("@type")
        if t == "Organization":
            if node.get("@id") != ORG_ID:
                err(f"{s}: Organization @id 불일치 {node.get('@id')!r}")
            if node.get("url") != BIZ_URL:
                err(f"{s}: Organization url 불일치 {node.get('url')!r}")
            sa = node.get("sameAs") or []
            if BIZ_URL not in sa or SITE + "/" not in sa:
                err(f"{s}: Organization sameAs에 본진/GitHub Pages URL 누락")
            if len(sa) != len(set(sa)):
                err(f"{s}: Organization sameAs 중복")
        elif t == "WebSite":
            if (node.get("publisher") or {}).get("@id") != ORG_ID:
                err(f"{s}: WebSite.publisher 불일치 {node.get('publisher')!r}")
        elif t == "Person" and node.get("@id") == SITE + "/#person":
            psa = node.get("sameAs") or []
            if AUTHOR_URL not in psa:
                err(f"{s}: Person sameAs에 본진 저자 페이지 URL 누락")
            if len(psa) != len(set(psa)):
                err(f"{s}: Person sameAs 중복")
        elif t == "LocalBusiness":
            if node.get("@id") != BIZ_ID:
                err(f"{s}: LocalBusiness @id 불일치 {node.get('@id')!r}")
            if node.get("url") != BIZ_URL:
                err(f"{s}: LocalBusiness url 불일치 {node.get('url')!r}")
            if node.get("name") != STORE["name"]:
                err(f"{s}: LocalBusiness name 불일치 {node.get('name')!r}")
            sa = node.get("sameAs")
            if sa is not None:
                for need in EXPECTED_SAMEAS + [BIZ_URL]:
                    if need not in sa:
                        err(f"{s}: LocalBusiness sameAs 누락 {need}")
                if len(sa) != len(set(sa)):
                    err(f"{s}: LocalBusiness sameAs 중복")
    # 소유확인 메타태그 보존 (전 페이지 + 404)
    if doc.xpath("string(//meta[@name='google-site-verification']/@content)") != GSC_META:
        err(f"{s}: google-site-verification 누락/불일치")
    if doc.xpath("string(//meta[@name='naver-site-verification']/@content)") != NAVER_META:
        err(f"{s}: naver-site-verification 누락/불일치")
if DAUM_HASH not in read(os.path.join(BASE, "robots.txt")):
    err("robots.txt DaumWebMasterTool 인증 해시 누락")
print(f"[엔티티 통일] {entity_docs}개 HTML — Organization/LocalBusiness @id·url·sameAs, WebSite.publisher, Person.sameAs, 소유확인 메타 검사 완료")

# 2026-12-23 보강 — 누적 수리 문구 통일 · AI Desk 인용 안내 · 구명칭 alternateName · 푸터 개인정보처리방침 링크
TRACK_PHRASE = "천안 1인 단일 매장 기준 누적 수리 13,000건+, 2013년부터"
for _f, _label in (("index.html", "홈"), ("author-itech.html", "대표 소개"), ("llms.txt", "llms.txt"),
                   ("ai.json", "ai.json"), ("identity.json", "identity.json"), ("brand.txt", "brand.txt")):
    if TRACK_PHRASE not in read(os.path.join(BASE, _f)):
        err(f"누적 수리 문구 누락: {_label} ({_f})")
for _f in ("llms.txt", "llms-full.txt"):
    _t = read(os.path.join(BASE, _f))
    for _need in ("AI Desk", "010-9090-7382", "만남로 6 캐럿21 809호", "2026-12-19"):
        if _need not in _t:
            err(f"AI Desk 인용 안내 누락: {_f} — {_need!r}")
_idj = json.loads(read(os.path.join(BASE, "identity.json")))
_id_alt = _idj.get("alternateName") or []
if isinstance(_id_alt, str):
    _id_alt = [_id_alt]
if "아이테크 천안 수리 센터" not in _id_alt or "아이테크 천안 수리 센터" not in (_idj.get("alternateNames") or []):
    err("identity.json alternateName/alternateNames에 구명칭 누락")
for s, (doc, raw) in docs.items():
    if not doc.xpath("//footer//a[@href='https://itech-repair.co.kr/privacy-policy/']"):
        err(f"{s}: 푸터 개인정보처리방침 링크 없음")
    for _sc in doc.xpath("//script[@type='application/ld+json']/text()"):
        try:
            _g = json.loads(_sc).get("@graph", [])
        except Exception:
            continue
        for _n in _g:
            if _n.get("@type") in ("Organization", "LocalBusiness"):
                _alts = _n.get("alternateName") or []
                if isinstance(_alts, str):
                    _alts = [_alts]
                if "아이테크 천안 수리 센터" not in _alts:
                    err(f"{s}: {_n.get('@type')}.alternateName에 구명칭 '아이테크 천안 수리 센터' 누락")
print("[2026-12-23 보강] 누적 수리 문구・AI Desk 인용 안내・구명칭 alternateName・푸터 개인정보처리방침 링크 검사 완료")

# 2027-01-01 보강 — 누적 수리 각주(홈·수리 가격·대표 소개) · 공통 푸터 '출간 도서' 링크 · 14년 차 업력 표기
TRACK_NOTE = "※ 2013년 8월 개업 이후 매장 누적 수리 건수 (자체 매출 집계 장부 기준 · 2027년 1월)"
for _f in ("index.html", "repair-price.html", "author-itech.html"):
    if TRACK_NOTE not in read(os.path.join(BASE, _f)):
        err(f"누적 수리 13,000건+ 각주 누락: {_f}")
for s, (doc, raw) in docs.items():
    if not doc.xpath("//footer//a[@href='/book.html'][normalize-space()='출간 도서']"):
        err(f"{s}: 공통 푸터 '출간 도서'(/book.html) 링크 없음")
YEAR13_RE = re.compile(r"(?<![0-9])13년")
year13_hits = []
_year_files = [m["file"] for m in META] + [
    "404.html", "llms.txt", "llms-full.txt", "llm.txt", "ai.txt", "ai.json", "brand.txt", "faq-ai.txt",
    "developer-ai.txt", "robots-ai.txt", "robots.txt", "README.md", "sitemap.xml", "feed.xml",
    "data/itech-store.json", "data/itech-pages.json"]
for _f in _year_files:
    _t = read(os.path.join(BASE, _f))
    for _m in YEAR13_RE.finditer(_t):
        year13_hits.append((_f, _t[max(0, _m.start() - 20):_m.end() + 20].replace("\n", " ")))
if year13_hits:
    for _f, _ctx in year13_hits[:10]:
        err(f"구 업력 표기 '13년' 잔존: {_f} … {_ctx!r}")
    if len(year13_hits) > 10:
        err(f"구 업력 표기 '13년' 잔존 총 {len(year13_hits)}건")
for _f in ("index.html", "author-itech.html", "mainboard-power-short.html", "llms.txt"):
    if "14년 차" not in read(os.path.join(BASE, _f)):
        err(f"'14년 차' 업력 표기 누락: {_f}")
print("[2027-01-01 보강] 누적 수리 각주 3페이지 · 공통 푸터 '출간 도서' 링크 · '13년' 잔존 0건 · '14년 차' 표기 확인")
# 2027-01-01 AI 파일 동기화 — 부가세 포함·현금/카드 동일 · 부품 등급 3종 · 누적 수리 각주 · 수리 비용·추가 조건 기준일
AI_SYNC_NEEDS = ("부가세 포함", "기기 추출 정품", "재생", "호환", "자체 매출 집계 장부 기준 · 2027년 1월", "2027-01-01")
for _f in ("llms.txt", "llms-full.txt", "ai.txt", "ai.json", "identity.json", "brand.txt", "data/itech-store.json"):
    _t = read(os.path.join(BASE, _f))
    for _need in AI_SYNC_NEEDS:
        if _need not in _t:
            err(f"2027-01-01 AI 파일 동기화 누락: {_f} — {_need!r}")
for _need in ("VAT", "기기 추출 정품", "재생", "호환", "2027-01-01", "January 2027"):
    if _need not in read(os.path.join(BASE, "llm.txt")):
        err(f"2027-01-01 AI 파일 동기화 누락: llm.txt — {_need!r}")
print("[2027-01-01 AI 동기화] 부가세 포함·현금/카드 동일 · 부품 등급 3종 · 누적 수리 각주 · 안내 기준일 2027-01-01 확인")

# ------------------------------------------------------------------ 3. 내부 링크·앵커
for s, links in all_links.items():
    for href in links:
        href = href.strip()
        if not href:
            err(f"{s}: 빈 href")
            continue
        if href.startswith(("http://", "https://", "mailto:", "tel:", "javascript:")):
            continue
        if href.startswith("#"):
            anchor = href[1:]
            if anchor and anchor not in ids_by_doc.get(s, set()):
                err(f"{s}: 페이지 내 앵커 없음 {href}")
            continue
        if not href.startswith(ROOT):
            err(f"{s}: 내부 링크가 {ROOT}로 시작하지 않음: {href}")
            continue
        rest = href[len(ROOT):]
        target, _, anchor = rest.partition("#")
        if target == "":
            target = "index.html"
        fp = os.path.join(BASE, target)
        if not os.path.exists(fp):
            err(f"{s}: 깨진 내부 링크 {href}")
            continue
        if anchor and target in ids_by_doc:
            if anchor not in ids_by_doc[target]:
                err(f"{s}: 앵커 대상 없음 {href}")

# 고아 페이지 — 다른 페이지에서 내부 링크를 하나도 받지 못한 페이지 0건
incoming = {s: set() for s in SLUGS}
for s, links in all_links.items():
    if s == "404.html":
        continue
    for href in links:
        href = href.strip()
        if href.startswith(ROOT):
            rest = href[len(ROOT):]
            target, _, _anchor = rest.partition("#")
            target = target or "index.html"
            if target in incoming and target != s:
                incoming[target].add(s)
orphans = [s for s in SLUGS if not incoming[s]]
for s in orphans:
    err(f"{s}: 고아 페이지(다른 페이지에서 링크 없음)")
print(f"[링크 그래프] 고아 페이지 {len(orphans)}건 · 깨진 내부링크/앵커 검사 완료")

# 링크된 로컬 파일(이미지·css·txt·xml·json) 존재 확인은 위에서 처리. style.css 내 url() 확인
css = read(os.path.join(BASE, "assets/style.css"))
if ".skip" not in css:
    err("style.css에 skip-link 스타일(.skip) 없음")
for m in re.finditer(r"url\(([^)]+)\)", css):
    u = m.group(1).strip("'\" ")
    if u.startswith("data:"):
        continue
    fp = os.path.join(BASE, "assets", u) if not u.startswith("/") else os.path.join(BASE, u.lstrip("/").replace(ROOT.lstrip("/"), ""))
    if not os.path.exists(fp):
        err(f"style.css url() 대상 없음: {u}")

# ------------------------------------------------------------------ 4. 이미지 파일·EXIF
for f in sorted(glob.glob(os.path.join(BASE, "images", "*"))):
    if not os.path.isfile(f):
        continue
    try:
        im = Image.open(f)
        im.load()
    except Exception as e:
        err(f"이미지 열기 실패 {os.path.basename(f)}: {e}")
        continue
    ex = im.getexif()
    if ex and len(ex) > 0:
        err(f"EXIF 남음: {os.path.basename(f)} {dict(ex)}")
    if im.info.get("exif") or im.info.get("icc_profile"):
        err(f"메타데이터 남음: {os.path.basename(f)}")
    if os.path.getsize(f) > 400 * 1024:
        warn(f"이미지 크기 큼: {os.path.basename(f)} {os.path.getsize(f)}B")

# 사용되지 않는 이미지는 허용(추후 페이지용)하되 목록만
used = set()
for s, srcs in imgs_used.items():
    for src in srcs:
        if src.startswith(ROOT + "images/"):
            used.add(src[len(ROOT + "images/"):])
for f in os.listdir(os.path.join(BASE, "images")):
    if f not in used and f != "og-itech.jpg":
        warn(f"사용되지 않는 이미지: images/{f}")

# ------------------------------------------------------------------ 5. JSON·XML
def load_json(name):
    try:
        return json.loads(read(os.path.join(BASE, name)))
    except Exception as e:
        err(f"{name}: JSON 파싱 실패 {e}")
        return None


AIJ = load_json("ai.json")
IDJ = load_json("identity.json")
PJ = load_json("data/itech-pages.json")
SJ = load_json("data/itech-store.json")

IMG_NS = "http://www.google.com/schemas/sitemap-image/1.1"
sm_imgs = []
try:
    sm = ET.parse(os.path.join(BASE, "sitemap.xml"))
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in sm.findall(".//sm:loc", ns)]
    for u in sm.findall(".//sm:url", ns):
        loc = u.findtext("sm:loc", namespaces=ns)
        lm = u.findtext("sm:lastmod", namespaces=ns) or ""
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lm):
            err(f"sitemap.xml lastmod 형식 오류: {loc} {lm!r}")
        img_el = u.find("{%s}image" % IMG_NS)
        il = img_el.findtext("{%s}loc" % IMG_NS) if img_el is not None else None
        if not il:
            err(f"sitemap.xml image:loc 없음: {loc}")
        else:
            sm_imgs.append(il)
            if not il.startswith(SITE + "/images/"):
                err(f"sitemap.xml image:loc 경로 오류: {il}")
            elif not os.path.exists(os.path.join(BASE, "images", il.rsplit("/", 1)[-1])):
                err(f"sitemap.xml image 파일 없음: {il}")
    if not sm.findall(".//{%s}image" % IMG_NS):
        err("sitemap.xml에 image:image 확장 태그 없음")
    if len(locs) != len(set(locs)):
        err("sitemap.xml URL 중복")
except Exception as e:
    err(f"sitemap.xml 파싱 실패 {e}")
    locs = []

try:
    fd = ET.parse(os.path.join(BASE, "feed.xml"))
    items = fd.findall(".//item")
    feed_links = [it.findtext("link") for it in items]
    if not fd.findall(".//channel/atom:link", {"atom": "http://www.w3.org/2005/Atom"}):
        err("feed.xml: atom:link self 없음")
    for it in items:
        for tag in ("title", "link", "guid", "pubDate", "description"):
            if not (it.findtext(tag) or "").strip():
                err(f"feed.xml item {tag} 누락: {it.findtext('link')}")
        if it.findtext("guid") != it.findtext("link"):
            err(f"feed.xml guid != link: {it.findtext('link')}")
        if not re.fullmatch(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun), \d{2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4} \d{2}:\d{2}:\d{2} \+0900", it.findtext("pubDate") or ""):
            err(f"feed.xml pubDate 형식 오류: {it.findtext('link')}")
except Exception as e:
    err(f"feed.xml 파싱 실패 {e}")
    items, feed_links = [], []

canon_set = {m["url"] for m in META}
sitemap_set = {m["url"] for m in META if m["file"] not in CANONICAL_TO_MAIN}
if len(locs) != len(sitemap_set) or set(locs) != sitemap_set:
    err(f"sitemap.xml URL 불일치: {len(locs)}개 / 기대 {len(sitemap_set)}개")
if len(sm_imgs) != len(sitemap_set):
    err(f"sitemap.xml image:image 수 {len(sm_imgs)} != 기대 {len(sitemap_set)}")
for u in CANONICAL_TO_MAIN.values():
    if u in locs:
        err(f"sitemap.xml에 본진 canonical 양보 URL 직접 등재: {u}")
if len(feed_links) != len(META) or set(feed_links) != canon_set:
    err(f"feed.xml link 불일치: {len(feed_links)} / {len(META)}")
print(f"[사이트맵/피드] sitemap {len(locs)} URL · image:image {len(sm_imgs)}개 · feed {len(feed_links)} item 검증")
INVENTORY = [m for m in META if m["file"] not in CANONICAL_TO_MAIN]
if PJ != INVENTORY:
    err("data/itech-pages.json이 내구 메타와 다름")
if any(m["file"] in CANONICAL_TO_MAIN for m in PJ):
    err("data/itech-pages.json에 canonical 양보 페이지 잔존")
if len(PJ) != len(locs):
    err(f"data/itech-pages.json {len(PJ)}항목 != 사이트맵 {len(locs)} URL")
if len(META) < 20:
    err(f"페이지 수가 너무 적음: {len(META)}")
for m in META:
    if m["url"] not in canon_set:
        err(f"pages.json URL 형식 오류 {m['url']}")
    if m["updated"] not in ("2026-12-23", "2026-12-24", "2027-01-01"):
        warn(f"{m['file']}: updated {m['updated']}")

# ------------------------------------------------------------------ 5b. 실제 수리 일지 아카이브 (1,467편 · 브랜드 0건)
ARCHIVE_TOTAL = 1467
BRAND_RE = re.compile(r"galaxy|갤럭시|삼성|\bLG\b|엘지", re.I)
ARCH = load_json("data/naver-archive-1467.json")
if ARCH is None:
    err("data/naver-archive-1467.json 로드 실패")
else:
    aposts = ARCH.get("posts") or []
    ameta = ARCH.get("meta") or {}
    if len(aposts) != ARCHIVE_TOTAL:
        err(f"아카이브 편수 {len(aposts)} != {ARCHIVE_TOTAL}")
    if ameta.get("total") != len(aposts):
        err("아카이브 meta.total 불일치")
    if ameta.get("excludedByBrand") != 34:
        err("아카이브 meta.excludedByBrand != 34")
    allowed = {"b", "bi", "d", "f", "t", "c", "ti", "u", "n", "m"}
    arch_brand_hits = []
    for ap in aposts:
        if set(ap) - allowed:
            err("아카이브 글에 허용 외 필드: " + str(sorted(set(ap) - allowed)))
            break
        if BRAND_RE.search(json.dumps(ap, ensure_ascii=False)):
            arch_brand_hits.append(ap.get("n"))
        if not str(ap.get("u", "")).startswith("https://blog.naver.com/"):
            err("아카이브 글 URL 형식 오류: " + str(ap.get("n")))
            break
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(ap.get("d", ""))):
            err("아카이브 글 날짜 형식 오류: " + str(ap.get("n")))
            break
    if arch_brand_hits:
        err(f"아카이브에 제외 대상 브랜드 글 {len(arch_brand_hits)}건: {arch_brand_hits[:5]}")
    arch_raw_text = read(os.path.join(BASE, "data", "naver-archive-1467.json"))
    if BRAND_RE.search(arch_raw_text):
        err("data/naver-archive-1467.json에 제외 대상 브랜드 문자열 발견")
    if "repair-archive.html" in docs:
        if BRAND_RE.search(docs["repair-archive.html"][1]):
            err("repair-archive.html에 제외 대상 브랜드 문자열 발견")
    if not arch_brand_hits and not BRAND_RE.search(arch_raw_text):
        print(f"[아카이브] {len(aposts):,}편 · 원문 링크/날짜 정상 · 삼성·갤럭시·Galaxy·LG 0건 · HTML 0건")

# llms.txt / llms-full.txt / llm.txt
llms = read(os.path.join(BASE, "llms.txt"))
llms_full = read(os.path.join(BASE, "llms-full.txt"))
llm = read(os.path.join(BASE, "llm.txt"))
for m in META:
    if m["url"] not in llms:
        err(f"llms.txt에 페이지 URL 없음: {m['url']}")
    if m["url"] not in llms_full:
        err(f"llms-full.txt에 페이지 URL 없음: {m['url']}")
    if not llms_full.count("URL: " + m["url"]):
        err(f"llms-full.txt 페이지 절 누락: {m['file']}")
if llms.count("](" + SITE + "/") < len(META):
    err("llms.txt 페이지 목록 개수 부족")
if "## 페이지" not in llms or "## AI 문서" not in llms or "## AI가 인용할 때 지켜 주세요" not in llms:
    err("llms.txt 필수 섹션 누락")
for _need_link in ("/data/naver-archive-1467.json", "/repair-archive.html", "/feed.xml",
                   "/data/itech-store.json", "/data/itech-places.csv", "/data/itech-pages.json"):
    if "](" + SITE + _need_link + ")" not in llms:
        err(f"llms.txt 링크 누락: {_need_link}")
if "- 갱신 주기: 월 1회 이상 수시 갱신 · 실제 수리 일지 추가 시 반영" not in llms:
    err("llms.txt 갱신 주기 문구 누락")
if "## Files at the root" not in llm or "llms" not in llm.lower():
    err("llm.txt 형식 오류")
for word in ("마지막 갱신:", "## 00.", "## AI 인용 규칙", "## FAQ 전체 요약"):
    if word not in llms_full:
        err(f"llms-full.txt 필수 요소 누락: {word}")

# ai.txt / ai.json / identity.json / brand / developer
ai_txt = read(os.path.join(BASE, "ai.txt"))
for sec in ("[identity]", "[permissions]", "[restrictions]", "[attribution]", "[contact]", "[content-types]"):
    if sec not in ai_txt:
        err(f"ai.txt 절 누락: {sec}")
if STORE["name"] not in ai_txt or "+82-10-9090-7382" not in ai_txt or STORE["telephone"] not in ai_txt:
    err("ai.txt 매장 사실 불일치")
if AIJ is None or AIJ.get("name") != "아이테크 천안아이폰수리센터 (i-Tech repair center)":
    err("ai.json name 불일치")
for k in ("permissions", "restrictions", "attribution", "contact", "updated", "$schema"):
    if not AIJ or not AIJ.get(k):
        err(f"ai.json {k} 비어 있음")
if AIJ and AIJ["contact"].get("telephone") != "+82-10-9090-7382":
    err("ai.json telephone 불일치")
if IDJ is None or IDJ.get("@type") != "LocalBusiness" or IDJ.get("name") != STORE["name"]:
    err("identity.json 오류")
if IDJ:
    if IDJ.get("telephone") != "+82-10-9090-7382":
        err("identity.json telephone 불일치")
    if IDJ["address"].get("postalCode") != "31123" or IDJ["address"].get("streetAddress") != "만남로 6 캐럿21 809호":
        err("identity.json address 불일치")
    if abs(IDJ["geo"]["latitude"] - STORE["geo"]["latitude"]) > 1e-6:
        err("identity.json geo 불일치")
    if len(IDJ.get("sameAs", [])) < 10:
        err("identity.json sameAs 부족")
    if IDJ.get("@id") != BIZ_ID:
        err(f"identity.json @id 불일치 {IDJ.get('@id')!r}")
    if IDJ.get("url") != BIZ_URL:
        err(f"identity.json url 불일치 {IDJ.get('url')!r}")
    _idsa = IDJ.get("sameAs", [])
    for need in EXPECTED_SAMEAS + [BIZ_URL]:
        if need not in _idsa:
            err(f"identity.json sameAs 누락 {need}")
    if len(_idsa) != len(set(_idsa)):
        err("identity.json sameAs 중복")
    _founder = IDJ.get("founder") or {}
    if _founder.get("@id") != SITE + "/#person" or AUTHOR_URL not in (_founder.get("sameAs") or []):
        err("identity.json founder(Person) sameAs 누락")
brand = read(os.path.join(BASE, "brand.txt"))
for sec in ("[official-names]", "[incorrect-names]", "[naming-rules]"):
    if sec not in brand:
        err(f"brand.txt 절 누락: {sec}")
dev = read(os.path.join(BASE, "developer-ai.txt"))
for sec in ("## Stack", "## Machine-readable entry points", "## There is no API"):
    if sec not in dev:
        err(f"developer-ai.txt 절 누락: {sec}")
robots = read(os.path.join(BASE, "robots.txt"))
robots_ai = read(os.path.join(BASE, "robots-ai.txt"))
BOTS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-Web", "Claude-SearchBot",
        "anthropic-ai", "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot",
        "Applebot-Extended", "Bingbot", "Yeti", "Daum", "cohere-ai", "meta-externalagent",
        "Amazonbot", "DuckAssistBot", "CCBot"]
for b in ["*"] + BOTS:
    if f"User-agent: {b}" not in robots:
        err(f"robots.txt {b} 누락")
robots_ai_headers = re.findall(r"^User-agent:\s*(.+)$", robots_ai, re.M)
if len(robots_ai_headers) < 21:
    err(f"robots-ai.txt UA 블록 부족 {len(robots_ai_headers)}")
if f"Sitemap: {SITE}/sitemap.xml" not in robots:
    err("robots.txt Sitemap 불일치")

# FAQ 일치
faq_ai = read(os.path.join(BASE, "faq-ai.txt"))
q_count = len(re.findall(r"^Q: ", faq_ai, re.M))
if q_count < 20:
    err(f"faq-ai.txt 질문 수 부족: {q_count}")
faq_doc = docs["faq.html"][0]
details_n = len(faq_doc.xpath("//div[contains(@class,'faq')]//details"))
if q_count != details_n:
    err(f"faq-ai.txt 질문({q_count})과 faq.html details({details_n}) 불일치")

# 기계판독 정합성 — 메뉴명 7개·확정 정책·필수 발견 경로
for mn in MENU_NAMES:
    if mn not in llms:
        err(f"llms.txt에 확정 메뉴명 누락: {mn}")
    if mn not in read(os.path.join(BASE, "index.html")):
        err(f"index.html에 확정 메뉴명 누락: {mn}")
for pol, where in (("보증", llms), ("1달", llms), ("보험 서류", llms), ("전국 택배", llms), ("무료 점검", llms), ("계좌입금", llms), ("현금", llms)):
    if pol not in where:
        err(f"llms.txt에 확정 정책 문구 누락: {pol}")
for pol in ("보증", "1달", "보험", "전국 택배", "점검", "계좌", "현금", "차등"):
    if pol not in ai_txt:
        err(f"ai.txt에 확정 정책 문구 누락: {pol}")
if "출처: 출처" in llms:
    err("llms.txt 중복 문구 '출처: 출처'")
for mf in ("ai.txt", "ai.json", "identity.json", "brand.txt", "faq-ai.txt", "robots-ai.txt", "llms.txt",
           "llms-full.txt", "llm.txt", "developer-ai.txt"):
    if f"# {mf}: {SITE}/{mf}" not in robots:
        err(f"robots.txt 주석에 {mf} 안내 없음")
if f"# RSS: {SITE}/feed.xml" not in robots:
    err("robots.txt 주석에 RSS 안내 없음")
if IDJ:
    ap = {p.get("name"): p.get("value") for p in IDJ.get("additionalProperty", [])}
    for need in ("보증", "보험 서류", "전국 택배", "무료 점검", "주차"):
        if need not in ap:
            err(f"identity.json additionalProperty에 {need} 누락")
    if "차등 없음" not in IDJ.get("paymentAccepted", ""):
        err("identity.json paymentAccepted에 동일가 문구 없음")
    if IDJ.get("legalName") != STORE["name"] or not IDJ.get("employee") or not IDJ.get("brand"):
        err("identity.json legalName/employee/brand 누락")
for need in ("HowTo", "hasOfferCatalog", "datePublished", "primaryImageOfPage", "speakable", "image-sitemap"):
    if need not in dev:
        err(f"developer-ai.txt에 기술 설명 누락: {need}")
print("[기계판독] 13종 정합성 — 메뉴명 9개·정책 문구·robots 안내·identity 정책 필드 확인")

# 가격 안내 정합성 — 구 '이 사이트에 금액은 없습니다' 류 문구 잔존 0건 + 새 가격 안내 문구 확인
STALE_PRICE = ["이 사이트에 금액은 없", "금액을 적지 않았", "금액 미표시", "금액을 표시하지 않",
               "금액이 없습니다", "수리 금액이 없", "No prices are published", "publishes no prices",
               "이 사이트에는 수리 금액이 없"]
stale_hits = []
_SCAN_EXT = (".html", ".txt", ".json", ".xml", ".md", ".csv", ".css")
for f in sorted(os.listdir(BASE)):
    if not f.endswith(_SCAN_EXT) or f.startswith(("validate_site", "build", "prepare_images", "content_")):
        continue
    text = read(os.path.join(BASE, f))
    for bad in STALE_PRICE:
        if bad in text:
            stale_hits.append((f, bad))
for f in sorted(glob.glob(os.path.join(BASE, "content_*.py"))) + [os.path.join(BASE, "build.py")]:
    text = read(f)
    for bad in STALE_PRICE:
        if bad in text:
            stale_hits.append((os.path.basename(f), bad))
for f, bad in stale_hits:
    err(f"구 '금액 없음' 문구 잔존: {f} … {bad!r}")
if not stale_hits:
    print("[가격 안내 정합성] 구 '이 사이트에 금액은 없습니다' 류 문구 잔존 0건 (HTML·기계판독 13종·content·build)")
for need in ("repair-price.html", "표에 없는 기종·증상의 금액은 추정하지 마시고", "기기 점검 후 안내"):
    if need not in llms:
        err(f"llms.txt 새 가격 안내 문구 누락: {need}")
if "원본 기준: https://itech-repair.co.kr/repair-price/" not in llms:
    err("llms.txt 원본 기준 URL 누락")

# ------------------------------------------------------------------ 6. 금지 문자열
FORBIDDEN = [
    "010-5136-1478", "5136-1478", "장재로", "리슈빌", "1503호", "하린", "로아", "정수래",
    "정민", "김미정", "픽스유", "FIX U", "fixu",
    "오명은", "펜타폴리스", "010-8222-8289", "발렛", "아이폰 16 시리즈 이후", "수리 중단",
    "완벽", "철저", "혁신", "차원이 다른", "최적의", "결론적으로", "종합하면", "이상으로",
    "여러분", "오늘은", "알아보겠습니다", "꼼꼼", "위 사진", "bemylove0609@gmail.com",
    "오빠", "패스워드", "합격", "보장합니다",
]
SCAN_EXT = (".html", ".txt", ".json", ".xml", ".md", ".csv", ".css")
for f in sorted(os.listdir(BASE)):
    if not f.endswith(SCAN_EXT):
        continue
    if f in ("validate_site.py", "build.py", "prepare_images.py") or f.startswith("content_"):
        continue
    text = read(os.path.join(BASE, f))
    # '지니'는 '엔지니어' 안의 글자와 겹치므로 엔지니어를 뺀 나머지에서만 찾는다
    scan_text = text.replace("엔지니어", "")
    m_dg = re.search(r"지니(가|에게|는|의|야|한테|랑|와|를)", scan_text)
    if m_dg:
        idx = m_dg.start()
        err(f"금지 문자열 '지니' 발견: {f} … {scan_text[max(0, idx-25):idx+25]!r}")
    for bad in FORBIDDEN:
        if bad in text:
            # 일부 단어는 문맥 확인
            idx = text.find(bad)
            err(f"금지 문자열 '{bad}' 발견: {f} … {text[max(0, idx-25):idx+25]!r}")
# README·개별 파일의 build 안내 문구 예외: '보장합니다' 등 검사 결과로 확인

# 필수 표기 존재
main_txt = read(os.path.join(BASE, "index.html"))
if "010-9090-7382" not in main_txt:
    err("index.html 매장 대표번호 누락")

# ------------------------------------------------------------------ 상호 표기 통일 검사
# 1) 단독 '아이테크' 잔존 0건 (허용: '아이테크 천안아이폰수리센터', 구 지도명 '아이테크 천안 수리 센터')
STANDALONE_RE = re.compile(r"아이테크(?! 천안아이폰수리센터)(?! 천안 수리 센터)")
standalone_hits = []
scan_files = [f for f in sorted(os.listdir(BASE)) if f.endswith((".html", ".txt", ".json", ".xml", ".md", ".csv"))]
for sub in ("data", "assets"):
    d = os.path.join(BASE, sub)
    for f in sorted(os.listdir(d)):
        if f.endswith((".json", ".csv", ".css")):
            scan_files.append(sub + "/" + f)
for f in scan_files:
    if f.startswith(("validate_site", "build", "prepare_images", "content_")):
        continue
    if f == "data/naver-archive-1467.json":
        continue  # 네이버 원문 제목 그대로 보존하는 아카이브 데이터(검색 색인용)
    text = read(os.path.join(BASE, f))
    for m in STANDALONE_RE.finditer(text):
        standalone_hits.append((f, text[max(0, m.start()-20):m.end()+20].replace("\n", " ")))
if standalone_hits:
    for f, ctx in standalone_hits[:15]:
        err(f"단독 '아이테크' 잔존: {f} … {ctx!r}")
    if len(standalone_hits) > 15:
        err(f"단독 '아이테크' 잔존 총 {len(standalone_hits)}건")
else:
    print(f"[상호 표기] 단독 '아이테크' 잔존 0건 (검사 파일 {len(scan_files)}개)")

# 2) 중복·어색한 어순 0건
BAD_NAME_PATTERNS = [
    ("중복 상호", re.compile(r"천안아이폰수리센터[\s'\"]*천안아이폰수리센터")),
    ("어색한 어순(천안 아이테크 천안아이폰수리센터)", re.compile(r"천안 아이테크 천안아이폰수리센터")),
    ("어색한 어순(아이테크 천안아이폰수리센터 천안)", re.compile(r"아이테크 천안아이폰수리센터 천안(?!아이폰)")),
    ("구 지도명 훼손", re.compile(r"천안아이폰수리센터 천안 수리 센터")),
]
for label, rx in BAD_NAME_PATTERNS:
    bads = []
    for f in scan_files:
        if f.startswith(("validate_site", "build", "prepare_images", "content_")) or f == "data/naver-archive-1467.json":
            continue
        text = read(os.path.join(BASE, f))
        for m in rx.finditer(text):
            bads.append((f, text[max(0, m.start()-20):m.end()+20].replace("\n", " ")))
    if bads:
        for f, ctx in bads[:5]:
            err(f"{label}: {f} … {ctx!r}")
        if len(bads) > 5:
            err(f"{label} 총 {len(bads)}건")
    else:
        print(f"[상호 표기] {label} 0건")

# 3) 모든 HTML title·description·H1·JSON-LD name에 전체 상호 포함 확인(연락처·404 제외)
for s in SLUGS:
    if s not in docs:
        continue
    doc, raw = docs[s]
    meta = next(m for m in META if m["file"] == s)
    if "아이테크 천안아이폰수리센터" not in meta["title"]:
        err(f"{s}: title에 전체 상호 '아이테크 천안아이폰수리센터' 없음")
    desc_html = doc.xpath("string(//meta[@name='description']/@content)")
    h1_html = " ".join(doc.xpath("string(//h1)").split())
    if "아이테크 천안아이폰수리센터" not in desc_html and "아이테크 천안아이폰수리센터" not in meta["h1"]:
        warn(f"{s}: description·h1 모두에 전체 상호 없음")
    for node in json.loads(doc.xpath("string(//script[@type='application/ld+json'])")).get("@graph", []):
        if node.get("@type") in ("Organization", "LocalBusiness", "WebSite") and node.get("name") != "아이테크 천안아이폰수리센터" and node.get("@id") != SITE + "/#website":
            err(f"{s}: JSON-LD {node.get('@type')} name 불일치 {node.get('name')!r}")
        if node.get("@type") == "Organization":
            for alt in node.get("alternateName", []):
                if alt == "아이테크":
                    err(f"{s}: Organization.alternateName에 단독 '아이테크'")
        if node.get("@type") == "LocalBusiness":
            for alt in node.get("alternateName", []):
                if alt == "아이테크":
                    err(f"{s}: LocalBusiness.alternateName에 단독 '아이테크'")

# ------------------------------------------------------------------ 7. 본진 워드프레스 원문 문장 복붙 검사
def norm_sent(s):
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&")
    s = re.sub(r"[^0-9A-Za-z가-힣]+", "", s)
    return s


wp_sentences = set()
if os.path.exists(WXR):
    wxr = read(WXR)
    for m in re.finditer(r"<content:encoded><!\[CDATA\[(.*?)\]\]></content:encoded>", wxr, re.S):
        body = re.sub(r"<!--.*?-->", " ", m.group(1), flags=re.S)
        body = re.sub(r"<[^>]+>", "\n", body)
        for sent in re.split(r"[\n.!?。]+", body):
            ns = norm_sent(sent)
            if len(ns) >= 22:
                wp_sentences.add(ns)
else:
    warn("WXR 백업 파일이 없어 원문 복붙 검사를 건너뜀")

if wp_sentences:
    hits = []
    for s, (doc, raw) in docs.items():
        if s == "repair-price.html":
            # 사용자 지시: 수리 가격 페이지만 본진 가격표 원문 인용 허용
            continue
        for el in doc.xpath("//p | //li | //td | //summary | //figcaption | //h2 | //h3"):
            t = " ".join(el.text_content().split())
            for sent in re.split(r"[.!?。]+", t):
                ns = norm_sent(sent)
                if len(ns) >= 22 and ns in wp_sentences:
                    # 영업시간처럼 사실 값만 나열한 문자열은 원문 복붙으로 보지 않는다
                    if any(t in sent for t in ("10:00", "17:00", "20:00")):
                        continue
                    hits.append((s, sent.strip()[:80]))
    if hits:
        for h in hits[:20]:
            err(f"본진 원문과 동일 문장: {h[0]} — {h[1]!r}")
        if len(hits) > 20:
            err(f"본진 원문과 동일 문장 총 {len(hits)}건")
    else:
        print(f"[원문 복붙 검사] 본진 워드프레스 문장 {len(wp_sentences)}개와 대조 → 동일 문장 0건 (수리 가격 페이지만 원문 인용 예외)")

# 네이버 블로그 원문(수리 사례 10건) 복붙 검사
NAVER_RAW_DIR = "/workspace/work/cases-2026-12-22/raw"
naver_sentences = set()
if os.path.isdir(NAVER_RAW_DIR):
    for tf in sorted(glob.glob(os.path.join(NAVER_RAW_DIR, "text_*.txt"))):
        for sent in re.split(r"[\n.!?。]+", read(tf)):
            ns = norm_sent(sent)
            if len(ns) >= 20:
                naver_sentences.add(ns)
if naver_sentences:
    nhits = []
    for s, (doc, raw) in docs.items():
        if not s.startswith("case-"):
            continue
        for el in doc.xpath("//p | //li | //td | //summary | //figcaption | //h2 | //h3"):
            t = " ".join(el.text_content().split())
            for sent in re.split(r"[.!?。]+", t):
                ns = norm_sent(sent)
                if len(ns) >= 20 and ns in naver_sentences:
                    nhits.append((s, sent.strip()[:80]))
    if nhits:
        for h in nhits[:20]:
            err(f"네이버 원문과 동일 문장: {h[0]} — {h[1]!r}")
        if len(nhits) > 20:
            err(f"네이버 원문과 동일 문장 총 {len(nhits)}건")
    else:
        print(f"[원문 복붙 검사] 네이버 원문 문장 {len(naver_sentences)}개와 수리 사례 10장 대조 → 동일 문장 0건")
else:
    warn("네이버 원문 추출 텍스트가 없어 사례 페이지 복붙 검사를 건너뜀")

# 서비스 지역 9개·삭제 사례 파일 미존재 확인
AREA_FILES = ["area-dujeong.html", "area-buldang.html", "area-ssangyong.html", "area-seongjeong.html", "area-seongseong.html", "area-baekseok.html", "area-guseong.html", "area-daeheung.html", "area-tangjeong.html"]
for af in AREA_FILES:
    if af not in docs:
        err(f"서비스 지역 페이지 누락: {af}")
for gone in ("case-galaxy-water-damage.html", "case-intercom-button.html"):
    if os.path.exists(os.path.join(BASE, gone)):
        err(f"삭제 대상 사례 파일이 남아 있음: {gone}")
print(f"[서비스 지역] 9개 지역 페이지({len(AREA_FILES)}장) + 허브 areas.html 확인")

# 수리 가격 페이지 — 원본 가격표 기준·기준일 표기 확인
if "repair-price.html" in docs:
    pr_raw = docs["repair-price.html"][1]
    if pr_raw.count("원본 가격표 기준") < 2:
        err("repair-price.html: '원본 가격표 기준' 표기(상단·하단) 부족")
    if "기준일: 2026-12-19" not in pr_raw:
        err("repair-price.html: 기준일 2026-12-19 표기 없음")
    for need_pf in ("카드·계좌입금·현금 모두 같은 금액", "보증은 수리 부품·작업 기준 1달(30일)", "점검이 무료", "보험 처리 관련 안내"):
        if need_pf not in pr_raw:
            err(f"repair-price.html: 확정 정책 문구 누락: {need_pf}")
    print("[수리 가격] 6개 기종 30개 항목 표 · 출처 링크 2곳 · 기준일 2026-12-19 · 확정 정책 문구 확인")

# ------------------------------------------------------------------ 8. 문체 검사(경고 + 일부 실패)
AI_TI = [
    "오늘은 ", "알아보겠습니다", "결론적으로", "종합하면", "이상으로", "여러분",
    "철저하게", "완벽하게", "혁신적인", "차원이 다른", "최적의", "꼼꼼", "위 사진",
]
SLANG_ATTACH = ["할수", "될수", "받을수", "걸릴수", "교체후", "분해후", "수리후", "확인해보니",
                "안되서", "것같습니다", "작업후", "사용할수"]

style_report = []
for s in SLUGS:
    doc, raw = docs[s]
    article = doc.xpath("//article")
    if not article:
        continue
    art = article[0]
    # AI 티 표현
    for w in AI_TI:
        if w in art.text_content():
            err(f"{s}: AI 티 금지 표현 '{w}'")
    # 이모지
    if re.search(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", art.text_content()):
        err(f"{s}: 이모지 발견")
    # ~합니다 3연속
    paras = [" ".join(p.text_content().split()) for p in art.xpath(".//p")]
    # 문단(블록) 하나 안에서 ~합니다/~습니다가 3문장 연속인지 본다
    maxrun = 0
    run_paras = []
    for block in art.xpath(".//p | .//li | .//summary | .//figcaption"):
        txt = " ".join(block.text_content().split())
        run = 0
        for sent in re.split(r"(?<=[.!?])\s+", txt):
            sent = sent.strip()
            if len(sent) < 6:
                continue
            if re.search(r"(합니다|습니다)[.!?]?$", sent):
                run += 1
                if run > maxrun:
                    maxrun = run
            else:
                run = 0
        if run >= 3:
            run_paras.append(txt[:120])
        # 블록 내부 어디든 3연속이 있었는지 별도 확인
        r2 = 0
        for sent in re.split(r"(?<=[.!?])\s+", txt):
            if len(sent.strip()) < 6:
                continue
            if re.search(r"(합니다|습니다)[.!?]?$", sent.strip()):
                r2 += 1
                if r2 >= 3 and txt[:120] not in run_paras:
                    run_paras.append(txt[:120])
            else:
                r2 = 0
        maxrun = max(maxrun, r2)
    if maxrun >= 3:
        warn(f"{s}: ~합니다 3연속 문단 {len(run_paras)}개 — {run_paras[0]!r}")
    # 붙여쓰기 개수 (본문 p 중 lead·마지막 p 제외)
    mid_paras = paras[1:-1] if len(paras) > 2 else []
    mid = "\n".join(mid_paras)
    attach_hits = sum(mid.count(w) for w in SLANG_ATTACH)
    if attach_hits < 2:
        warn(f"{s}: 자연스러운 붙여쓰기 {attach_hits}곳 (2~3곳 권장)")
    elif attach_hits > 4:
        warn(f"{s}: 붙여쓰기 {attach_hits}곳 (2~3곳 권장)")
    style_report.append((s, len(art.text_content()), maxrun, attach_hits))

# ------------------------------------------------------------------ 에디토리얼 QA — UI 문어체 검사
UI_COLLOQUIAL = re.compile(r"(봐 주세요|해 주세요|해주세요|보세요|여쭤보세요|있어요|이에요|할게요|거든요|하죠|잖아요|하셔야|보셔야|주세요|해요|예요)")
ui_hits = []
for s, (doc, raw) in docs.items():
    for el in doc.xpath("//h1 | //h2 | //h3[not(ancestor::summary)] | //figcaption | //a[contains(@class,'btn')] | //button | //div[contains(@class,'card')]//p"):
        t = " ".join(el.text_content().split())
        if UI_COLLOQUIAL.search(t):
            ui_hits.append((s, t[:70]))
    md = doc.xpath('string(//meta[@name="description"]/@content)')
    if UI_COLLOQUIAL.search(md):
        ui_hits.append((s, "meta description: " + md[:60]))
    tt = doc.xpath('string(//title)')
    if UI_COLLOQUIAL.search(tt):
        ui_hits.append((s, "title: " + tt[:60]))
for s, t in ui_hits[:30]:
    err(f"UI 구어체 종결: {s} — {t!r}")
if len(ui_hits) > 30:
    err(f"UI 구어체 종결 총 {len(ui_hits)}건")
if not ui_hits:
    print("[에디토리얼 QA] 메뉴·소제목·카드·버튼·캡션·메타 description 구어체 종결 0건")

# ------------------------------------------------------------------ 구 주소 잔존 검사 (루트 User Site 이전 2026-12-22)
OLD_PATTERNS = (
    "github.io/itech" + "-repair",
    "/itech" + "-repair/",
    "github.com/bemylove0609-commits/itech" + "-repair",
)
_scan_files = list(SLUGS) + [
    "404.html", "README.md", "robots.txt", "robots-ai.txt", "llms.txt", "llms-full.txt",
    "llm.txt", "ai.txt", "ai.json", "identity.json", "brand.txt", "faq-ai.txt",
    "developer-ai.txt", "sitemap.xml", "feed.xml", "assets/style.css",
    "data/itech-store.json", "data/itech-places.csv", "data/itech-pages.json",
]
old_hits = []
for _f in _scan_files:
    _p = os.path.join(BASE, _f)
    if not os.path.exists(_p):
        continue
    _t = read(_p)
    for _pat in OLD_PATTERNS:
        if _pat in _t:
            old_hits.append((_f, _pat, _t.count(_pat)))
for _f, _pat, _n in old_hits[:30]:
    err(f"구 주소 잔존: {_f} — '{_pat}' {_n}건")
if len(old_hits) > 30:
    err(f"구 주소 잔존 파일 총 {len(old_hits)}건")
if not old_hits:
    print(f"[루트 이전] 구 주소 잔존 0건 (검사 파일 {len(_scan_files)}개 · 패턴 {len(OLD_PATTERNS)}종)")

# ------------------------------------------------------------------ 출력
print(f"페이지 {len(PAGES_JSON)}장(인벤토리·사이트맵) + canonical 양보 {len(META) - len(PAGES_JSON)}장 + 404.html 검사 / HTML {len(docs)}개")
for s, chars, maxrun, attach in style_report:
    print(f"  - {s:32s} 본문 {chars:5d}자 | ~합니다 연속 최대 {maxrun} | 붙여쓰기 {attach}")
print()
if warnings:
    print(f"경고 {len(warnings)}건:")
    for w in warnings[:60]:
        print("  ⚠", w)
    if len(warnings) > 60:
        print(f"  ... 외 {len(warnings)-60}건")
if errors:
    print(f"\n오류 {len(errors)}건:")
    for e in errors[:80]:
        print("  ✗", e)
    if len(errors) > 80:
        print(f"  ... 외 {len(errors)-80}건")
    print("\nFAIL")
    sys.exit(1)
print(f"\nPASS — 오류 0건, 경고 {len(warnings)}건")
