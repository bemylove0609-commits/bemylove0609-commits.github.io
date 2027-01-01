# -*- coding: utf-8 -*-
"""공통 HTML 조각 도우미. {{R}} 자리표시자는 build.py가 사이트 루트 경로로 치환한다."""
import html as _html
import os
import re as _re
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PH = "{{R}}"
# 누적 수리 13,000건+ 각주 — 홈·수리 가격·대표 소개에서 같이 쓰는 1줄 (기준 2027-01-01)
TRACK_NOTE = "※ 2013년 8월 개업 이후 매장 누적 수리 건수 (자체 매출 집계 장부 기준 · 2027년 1월)"
_DIMS = {}


def dims(name):
    if name not in _DIMS:
        with Image.open(os.path.join(HERE, "images", name)) as im:
            _DIMS[name] = (im.width, im.height)
    return _DIMS[name]


def img(name, alt, priority=False, lazy=True, caption=None, cls="photo", style=None):
    w, h = dims(name)
    if priority:
        extra = ' fetchpriority="high" loading="eager" decoding="async"'
    elif lazy:
        extra = ' loading="lazy" decoding="async"'
    else:
        extra = ' decoding="async"'
    style_attr = f' style="{style}"' if style else ''
    tag = (f'<img src="{PH}images/{name}" alt="{alt}" width="{w}" height="{h}"'
           f'{extra} class="{cls}"{style_attr}>')
    if caption:
        return f'<figure class="photo">{tag}<figcaption>{caption}</figcaption></figure>'
    return tag


def tbl(headers, rows, cls="", label=None):
    head = "".join(f'<th scope="col">{c}</th>' for c in headers)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    if not label:
        plain = [_re.sub(r"<[^>]+>", "", str(c)).strip() for c in headers]
        label = " · ".join(plain) + " 표"
    aria = _html.escape(label, quote=True)
    return (f'<div class="tablewrap"><table class="{cls}" aria-label="{aria}"><thead><tr>{head}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def faqs(items, heading="자주 묻는 질문", intro=""):
    out = [f'<div class="faq">', f"<h2>{heading}</h2>"]
    if intro:
        out.append(f'<p>{intro}</p>')
    for q, a in items:
        out.append(f"<details><summary><h3>{q}</h3></summary><p>{a}</p></details>")
    out.append("</div>")
    return "\n".join(out)


def kv(items):
    inner = "".join(f"<div><b>{b}</b><span>{s}</span></div>" for b, s in items)
    return f'<div class="kv">{inner}</div>'


def steps(items):
    lis = "".join(f"<li><b>{t}</b><span>{d}</span></li>" for t, d in items)
    return f'<ol class="steps">{lis}</ol>'


def notes(items):
    return '<ul class="notes">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def note(html):
    return f'<div class="note">{html}</div>'


def quickfind(items, label="증상으로 빠른 찾기"):
    """items: list of (label, href). 증상별 빠른 찾기 칩 묶음."""
    links = "".join(f'<a href="{PH}{href}">{text}</a>' for text, href in items)
    return (f'<div class="qf"><span class="qf-label">{label}</span>'
            f'<div class="qf-links">{links}</div></div>')


def cards(items):
    """items: list of dict(title, text, href=None, soon=False)"""
    out = ['<div class="cards">']
    for it in items:
        if it.get("href"):
            out.append(
                f'<a class="card" href="{PH}{it["href"]}"><h3>{it["title"]}</h3>'
                f'<p>{it["text"]}</p><span class="more">자세히 보기 →</span></a>')
        else:
            out.append(
                f'<div class="card soon"><h3>{it["title"]}<span class="badge">준비 중</span></h3>'
                f'<p>{it["text"]}</p></div>')
    out.append("</div>")
    return "\n".join(out)


def cta(title="기종·증상 상담 접수 안내",
        text="충남 천안시 동남구 만남로 6 캐럿21 809호 · 평일 10:00~20:00 · 토요일 10:00~17:00 · 일요일 휴무 · 지하주차장 이용 가능"):
    return f'''<div class="cta">
<h2>{title}</h2>
<p>{text}</p>
<div class="btnrow cta-row">
<a class="btn solid" href="tel:+821090907382">전화 상담 010-9090-7382</a>
<a class="btn kakao" href="https://pf.kakao.com/_EGlxan/chat" target="_blank" rel="noopener">카카오톡 상담</a>
<a class="btn naver" href="https://talk.naver.com/ct/wcautu" target="_blank" rel="noopener">네이버 톡톡</a>
<a class="btn ghost" href="{PH}visit.html">오시는 길·택배</a>
</div>
<p class="cta-note">전국 택배 접수 가능 · 카카오톡 상담 <b>itech7787</b> · 네이버 톡톡 문의</p>
</div>'''


def back(href="services.html", label="모델별 수리 항목 전체 보기"):
    return f'<p class="backlink"><a href="{PH}{href}">← {label}</a></p>'


def before_after(before_name, before_alt, after_name, after_alt, label="수리 전·후 비교 슬라이더", hint="밀어서 비교"):
    """같은 기기의 실제 수리 전·후 사진을 포개 놓고 좌우로 밀어 비교하는 슬라이더."""
    bw, bh = dims(before_name)
    aw, ah = dims(after_name)
    knob = ('<span class="ba-knob" aria-hidden="true">'
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
            'stroke-linecap="round" stroke-linejoin="round"><path d="M9.5 7 4.5 12l5 5M14.5 7l5 5-5 5"/></svg></span>')
    script = ('<script>(function(){var bs=document.querySelectorAll("[data-ba]");'
              'for(var i=0;i<bs.length;i++){(function(b){if(b.getAttribute("data-ba-ready"))return;'
              'b.setAttribute("data-ba-ready","1");var r=b.querySelector(".ba-range");if(!r)return;'
              'function s(){b.style.setProperty("--pos",r.value+"%");}'
              'function m(x){var c=b.getBoundingClientRect();if(!c.width)return;'
              'r.value=Math.max(0,Math.min(100,Math.round((x-c.left)/c.width*100)));s();}'
              'b.addEventListener("pointerdown",function(e){if(e.pointerType==="mouse"&&e.button!==0)return;'
              'try{b.setPointerCapture(e.pointerId);}catch(err){}try{r.focus({preventScroll:true});}catch(err){}'
              'b.classList.add("ba--drag");m(e.clientX);});'
              'b.addEventListener("pointermove",function(e){if(b.classList.contains("ba--drag"))m(e.clientX);});'
              'function e2(){b.classList.remove("ba--drag");}'
              'b.addEventListener("pointerup",e2);b.addEventListener("pointercancel",e2);'
              'r.addEventListener("input",s);r.addEventListener("change",s);s();})(bs[i]);}})();</script>')
    return f'''<div class="ba" data-ba>
  <img class="ba-img" src="{PH}images/{before_name}" alt="{before_alt}" width="{bw}" height="{bh}" loading="lazy" decoding="async">
  <img class="ba-img ba-after" src="{PH}images/{after_name}" alt="{after_alt}" width="{aw}" height="{ah}" loading="lazy" decoding="async">
  <span class="ba-tag ba-tag-before" aria-hidden="true">BEFORE</span>
  <span class="ba-tag ba-tag-after" aria-hidden="true">AFTER</span>
  <span class="ba-hint" aria-hidden="true">{hint}</span>
  <span class="ba-line" aria-hidden="true"></span>
  {knob}
  <input class="ba-range" type="range" min="0" max="100" value="50" step="1" aria-label="{label}">
</div>
{script}'''


def wp(url):
    """본진 링크. UTM은 build.py가 붙인다."""
    return url


# 본진(itech-repair.co.kr) 공개 글 주소 (WXR 백업 2026-12-19 기준, 읽기 전용 참고)
WP = {
    "home": "https://itech-repair.co.kr/",
    "price": "https://itech-repair.co.kr/repair-price/",
    "cases": "https://itech-repair.co.kr/blog/",
    "faq": "https://itech-repair.co.kr/faq/",
    "visit": "https://itech-repair.co.kr/%ec%95%84%ec%9d%b4%ed%85%8c%ed%81%ac-%ec%98%a4%ec%8b%9c%eb%8a%94-%ea%b8%b8-%eb%b0%8f-%ec%88%98%eb%a6%ac-%ec%a0%91%ec%88%98%ed%95%98%eb%8a%94-%eb%b0%a9%eb%b2%95/",
    "privacy": "https://itech-repair.co.kr/privacy-policy/",
    "macbook_cat": "https://itech-repair.co.kr/category/macbook-repair/",
    "case_macbook_battery": "https://itech-repair.co.kr/cheonan-macbook-battery-replacement-itech/",
    "case_macbook_a1990": "https://itech-repair.co.kr/cheonan-macbook-pro-a1990-a1953-battery/",
    "case_ipad_a2436": "https://itech-repair.co.kr/cheonan-ipad-pro-12-9-a2436-battery-replacement/",
    "case_gopro10_wifi": "https://itech-repair.co.kr/gopro-hero-10-black-wifi-bluetooth-removal/",
    "case_iphone_screen_line": "https://itech-repair.co.kr/%ec%b2%9c%ec%95%88-%ec%95%84%ec%9d%b4%ed%8f%b0-%ec%88%98%eb%a6%ac-%ec%95%84%ec%9d%b4%ed%8f%b0-%ec%95%a1%ec%a0%95-%ed%99%94%eb%a9%b4%ec%97%90-%eb%85%b9%ec%83%89-%eb%b3%b4%eb%9d%bc%ec%83%89-%ed%9d%b0/",
    "case_iphone_battery": "https://itech-repair.co.kr/%ec%b2%9c%ec%95%88-%ec%95%84%ec%9d%b4%ed%8f%b0-%ec%88%98%eb%a6%ac%ec%99%80-%eb%b6%88%eb%9f%89-%eb%b0%b0%ed%84%b0%eb%a6%ac-%ea%b5%90%ec%b2%b4-%ec%9e%91%ec%97%85-%ea%b3%bc%ec%a0%95-%ec%95%88%eb%82%b4/",
    "case_ipad_screen": "https://itech-repair.co.kr/%ec%b2%9c%ec%95%88-%ec%95%84%ec%9d%b4%ed%8c%a8%eb%93%9c-%ec%95%a1%ec%a0%95-%ec%88%98%eb%a6%ac-%ec%97%85%ec%b2%b4-%ec%95%84%ec%9d%b4%ed%85%8c%ed%81%ac-%ec%9c%a0%eb%a6%ac-%ed%8c%8c%ec%86%90-%ea%b5%90/",
    "case_ipad_charging": "https://itech-repair.co.kr/%ec%b2%9c%ec%95%88-%ec%95%84%ec%9d%b4%ed%8c%a8%eb%93%9c-%ec%88%98%eb%a6%ac-%ec%b6%a9%ec%a0%84-%eb%b6%88%eb%9f%89-%eb%8b%a8%ec%9e%90-%ea%b5%90%ec%b2%b4-%ec%9e%91%ec%97%85-%ec%97%85%ec%b2%b4/",
    "case_ipad_a1934": "https://itech-repair.co.kr/%ec%95%84%ec%9d%b4%ed%8c%a8%eb%93%9c-%ed%94%84%eb%a1%9c-11%ec%9d%b8%ec%b9%98-1%ec%84%b8%eb%8c%80a1934-%ec%b6%a9%ec%a0%84-%eb%b6%88%eb%9f%89-%eb%8b%a8%ec%9e%90-%eb%b6%80%ec%8b%9d-%eb%ac%b8%ec%a0%9c/",
    "case_ipad_mainboard": "https://itech-repair.co.kr/%ec%b2%9c%ec%95%88-%ec%95%84%ec%82%b0-%ec%95%84%ec%9d%b4%ed%8c%a8%eb%93%9c-%ec%88%98%eb%a6%ac-%ec%95%84%ec%9d%b4%ed%8c%a8%eb%93%9c-%eb%a9%94%ec%9d%b8%eb%b3%b4%eb%93%9c-%eb%b6%88%eb%9f%89-%ed%9a%8c/",
    "case_gopro8_water": "https://itech-repair.co.kr/%ea%b3%a0%ed%94%84%eb%a1%9c-%ec%82%ac%ec%84%a4-%ec%88%98%eb%a6%ac%ec%a0%90-%ea%b3%a0%ed%94%84%eb%a1%9c8-%ec%b9%a8%ec%88%98%eb%a1%9c-%ec%9d%b8%ed%95%9c-%ec%a0%84%ec%9b%90-%eb%b6%88%eb%9f%89-%eb%a9%94/",
    "case_switch_charging": "https://itech-repair.co.kr/%ec%b2%9c%ec%95%88-%eb%8b%8c%ed%85%90%eb%8f%84-%ec%8a%a4%ec%9c%84%ec%b9%98-%ec%88%98%eb%a6%ac-%ec%a0%84%eb%ac%b8-%ec%97%85%ec%b2%b4-%ec%b6%a9%ec%a0%84-%eb%b6%88%eb%9f%89/",
    "news_gukje": "https://www.gukjenews.com/news/articleView.html?idxno=460542",
}
