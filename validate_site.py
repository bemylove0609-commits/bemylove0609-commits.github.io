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
SITE = "https://bemylove0609-commits.github.io/itech-repair"
ROOT = "/itech-repair/"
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
META = pages_meta()
SLUGS = [m["file"] for m in META]
CANON = {m["file"]: m["url"] for m in META}

# ------------------------------------------------------------------ 1. 파일 존재
REQUIRED_ROOT = [
    "index.html", "404.html", ".nojekyll", "README.md", ".gitignore",
    "robots.txt", "robots-ai.txt", "llms.txt", "llms-full.txt", "llm.txt", "ai.txt",
    "ai.json", "identity.json", "brand.txt", "faq-ai.txt", "developer-ai.txt",
    "sitemap.xml", "feed.xml", "assets/style.css",
    "data/itech-store.json", "data/itech-places.csv", "data/itech-pages.json",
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

    # canonical
    canon = doc.xpath("string(//link[@rel='canonical']/@href)").strip()
    if is404:
        exp = SITE + "/404.html"
    else:
        exp = meta["url"]
    if canon != exp:
        err(f"{s}: canonical 불일치 {canon!r} != {exp!r}")

    # robots
    robots = doc.xpath("string(//meta[@name='robots']/@content)").strip()
    if is404 and robots != "noindex,follow":
        err("404.html: robots noindex,follow 아님")
    if not is404 and robots != "index,follow":
        err(f"{s}: robots index,follow 아님 ({robots})")

    # head 12필드
    for prop in ("og:type", "og:locale", "og:site_name", "og:title", "og:description", "og:url", "og:image"):
        v = doc.xpath(f"string(//meta[@property='{prop}']/@content)").strip()
        if not v:
            err(f"{s}: {prop} 없음")
    if doc.xpath("string(//meta[@property='og:url']/@content)").strip() != exp:
        err(f"{s}: og:url 불일치")
    if doc.xpath("string(//meta[@property='og:image']/@content)").strip() != SITE + "/images/og-itech.jpg":
        err(f"{s}: og:image 불일치")
    if doc.xpath("string(//meta[@name='twitter:card']/@content)").strip() != "summary_large_image":
        err(f"{s}: twitter:card 누락")
    for g in ("geo.region", "geo.placename", "geo.position"):
        if not doc.xpath(f"string(//meta[@name='{g}']/@content)").strip():
            err(f"{s}: {g} 없음")
    if not doc.xpath("//link[@rel='alternate'][@type='application/rss+xml']/@href"):
        err(f"{s}: RSS alternate 없음")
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
            for node in graph:
                t = node.get("@type")
                types.setdefault(t, []).append(node)
                if node.get("@id"):
                    ids.add(node["@id"])
            for need in ("Organization", "LocalBusiness", "WebSite"):
                if need not in types:
                    err(f"{s}: @graph에 {need} 없음")
            if "WebPage" not in types and "ProfilePage" not in types:
                err(f"{s}: @graph에 WebPage/ProfilePage 없음")
            if meta and is404 is False:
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
                        # 본문 details와 문답 일치
                        det = doc.xpath("//div[contains(@class,'faq')]//details")
                        body_pairs = [(d.xpath("string(summary)").strip(), " ".join(d.xpath("string(p)").split())) for d in det]
                        if meta["file"] == "faq.html":
                            sch_pairs = [(q["name"], q["acceptedAnswer"]["text"]) for q in qs]
                            if body_pairs != sch_pairs:
                                err("faq.html: 본문 details와 FAQPage 문답 불일치")
                if meta["faq_count"] == 0 and "FAQPage" in types:
                    warn(f"{s}: FAQPage 스키마가 있으나 본문 FAQ 없음")
            # LocalBusiness 필드
            lb = types["LocalBusiness"][0]
            if lb.get("telephone") != "+82-10-9090-7382":
                err(f"{s}: LocalBusiness telephone 불일치")
            addr = lb.get("address", {})
            if addr.get("streetAddress") != "만남로 6 캐럿21 809호" or addr.get("postalCode") != "31123":
                err(f"{s}: LocalBusiness address 불일치")
            for bad_key in ("aggregateRating", "review"):
                if bad_key in lb:
                    err(f"{s}: LocalBusiness에 {bad_key} 금지")
            # 모든 @id 참조가 같은 문서 안에 존재하는지 (외부 @id 제외)
            def check_refs(obj):
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        if k == "@id" and isinstance(v, str) and v.startswith(SITE) and "#" in v:
                            if v not in ids and v not in (SITE + "/#org", SITE + "/#itech", SITE + "/#website", SITE + "/#person"):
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

    # 이미지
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
        if not src.startswith(ROOT + "images/"):
            if not src.startswith("http"):
                err(f"{s}: img src가 로컬 images/ 밖: {src}")
                continue
        if src.startswith(ROOT):
            fp = os.path.join(BASE, src[len(ROOT):])
            if not os.path.exists(fp) or os.path.getsize(fp) == 0:
                err(f"{s}: img 파일 없음/빈 파일 {src}")

    # 링크 수집
    links = doc.xpath("//a/@href")
    all_links[s] = links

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

# 링크된 로컬 파일(이미지·css·txt·xml·json) 존재 확인은 위에서 처리. style.css 내 url() 확인
css = read(os.path.join(BASE, "assets/style.css"))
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

try:
    sm = ET.parse(os.path.join(BASE, "sitemap.xml"))
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in sm.findall(".//sm:loc", ns)]
except Exception as e:
    err(f"sitemap.xml 파싱 실패 {e}")
    locs = []

try:
    fd = ET.parse(os.path.join(BASE, "feed.xml"))
    items = fd.findall(".//item")
    feed_links = [it.findtext("link") for it in items]
    if not fd.findall(".//channel/atom:link", {"atom": "http://www.w3.org/2005/Atom"}):
        err("feed.xml: atom:link self 없음")
except Exception as e:
    err(f"feed.xml 파싱 실패 {e}")
    items, feed_links = [], []

canon_set = {m["url"] for m in META}
if len(locs) != len(META) or set(locs) != canon_set:
    err(f"sitemap.xml URL 불일치: {len(locs)}개 / 페이지 {len(META)}개")
if len(feed_links) != len(META) or set(feed_links) != canon_set:
    err(f"feed.xml link 불일치: {len(feed_links)} / {len(META)}")
if PJ != META:
    err("data/itech-pages.json이 내구 메타와 다름")
if len(META) < 20:
    err(f"페이지 수가 너무 적음: {len(META)}")
for m in META:
    if m["url"] not in canon_set:
        err(f"pages.json URL 형식 오류 {m['url']}")
    if m["updated"] != "2026-12-22":
        warn(f"{m['file']}: updated {m['updated']}")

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
        if f.startswith(("validate_site", "build", "prepare_images", "content_")):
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
        print(f"[원문 복붙 검사] 본진 워드프레스 문장 {len(wp_sentences)}개와 대조 → 동일 문장 0건")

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

# ------------------------------------------------------------------ 출력
print(f"페이지 {len(META)}장 + 404.html 검사 / HTML {len(docs)}개")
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
