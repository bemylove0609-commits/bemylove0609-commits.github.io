# -*- coding: utf-8 -*-
"""실제 수리 일지 아카이브 — 네이버 공식 블로그 4곳(네블1~4) 공개 글 1,467편 색인.

- 원본 인덱스: work/naver-archive-index-2026-12-24.json (필터본 1,472편)
- 2026-12-24 사용자 지시로 브랜드 글 5편을 추가 제외해 최종 1,467편으로 공개한다.
  · 삼성 브랜드 4편(삼성 이지온 초인종·인터폰 3, 삼성 스마트빔 1)
  · 카테고리 LG 1편(LG G Pro / 지프로 액정 수리, 기종 분류가 iPhone으로 잘못 잡혀 1차 필터를 빠져나온 글)
- 공개 산출물(HTML·JSON) 어디에도 삼성·갤럭시·Galaxy·LG 문자열이 남지 않지 않도록 검증한다.
- 제목·발행일·블로그·기종 분류·내용 유형·원본 URL만 수록하고 본문 문장은 옮기지 않는다.
"""
import html as _html
import json
import os
import re

from content_common import PH, img, tbl, notes, note, cta

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, "..", "naver-archive-index-2026-12-24.json"))
PUBLIC = os.path.join(HERE, "data", "naver-archive-1467.json")

UPDATED = "2026-12-24"
EXPECTED_TOTAL = 1467

# 추가 제외 5편 — 브랜드 글(삼성 4 + LG 1)
EXTRA_EXCLUDED = {
    "222916584565": "삼성 이지온 화장실 인터폰 시계",
    "222912118454": "삼성 이지온 초인종(SHT-CN510K)",
    "222626764084": "삼성 이지온 초인종 인터폰",
    "221767056888": "삼성 스마트빔 SSB-11DLWA10",
    "220215015429": "LG G Pro(지프로) 액정 수리 — 카테고리 LG",
}
BRAND_RE = re.compile(r"galaxy|갤럭시|삼성|\bLG\b|엘지", re.I)

BLOG_ORDER = ["bemylove0609", "glass_dr", "ehdals181", "gopro-fix"]
BLOG_LABEL = {"bemylove0609": "네블1", "glass_dr": "네블2", "ehdals181": "네블3", "gopro-fix": "네블4"}
FAMILY_ORDER = ["iPhone", "iPad", "Mac", "iPod", "GoPro", "Nintendo Switch", "BlackBerry", "Surface", "기타 기기", "해당 없음"]
TYPE_ORDER = ["수리·작업", "팁·정보", "리뷰·일상", "일상·기타", "공지·문의"]

# 대표 살아 있는 링크 30편 — 2026-12-24 m.blog.naver.com/{blogId}/{logNo} HTTP 200·제목 일치 확인(30/30)
REP_LOGNO = (
    "224526501420", "224523715599", "224522901745", "224522661079",
    "224511667081", "224421020508", "224420900826", "224420834590",
    "224412698071", "224399073000", "224390636783", "224304642950",
    "224299200959", "224295769763", "224294402585", "224293318951",
    "224279092074", "224278860062", "224256024618", "224239718223",
    "224084447123", "224076783286", "223374067445", "223372698329",
    "223372620557", "223370824810", "223298667125", "223222882784",
    "222129077494", "110170622480",
)


def _sort_key(p):
    return (p["d"], p["n"])


def _meta_for(posts):
    by_blog = {bi: 0 for bi in BLOG_ORDER}
    by_blog_range = {bi: {"from": None, "to": None} for bi in BLOG_ORDER}
    by_family = {f: 0 for f in FAMILY_ORDER}
    by_family_repair = {f: 0 for f in FAMILY_ORDER}
    by_type = {t: 0 for t in TYPE_ORDER}
    years = {}
    for p in posts:
        bi = p["bi"]
        by_blog[bi] = by_blog.get(bi, 0) + 1
        r = by_blog_range.setdefault(bi, {"from": None, "to": None})
        if r["from"] is None or p["d"] < r["from"]:
            r["from"] = p["d"]
        if r["to"] is None or p["d"] > r["to"]:
            r["to"] = p["d"]
        f = p["f"]
        by_family[f] = by_family.get(f, 0) + 1
        if p["t"] == "수리·작업":
            by_family_repair[f] = by_family_repair.get(f, 0) + 1
        by_type[p["t"]] = by_type.get(p["t"], 0) + 1
        y = p["d"][:4]
        years[y] = years.get(y, 0) + 1
    return {
        "title": "네블1~4 실제 수리 일지 아카이브 인덱스 (공개본)",
        "basisDate": UPDATED,
        "total": len(posts),
        "range": {"from": min(p["d"] for p in posts), "to": max(p["d"] for p in posts)},
        "byBlog": by_blog,
        "byBlogRange": by_blog_range,
        "byFamily": by_family,
        "byFamilyRepair": by_family_repair,
        "byType": by_type,
        "yearCounts": {y: years[y] for y in sorted(years)},
        "excludedByBrand": 34,
        "note": "제목·발행일·기종 분류·내용 유형·블로그·원본 링크만 수록했습니다. 본문 텍스트는 포함하지 않습니다. 기종과 내용 유형은 제목 키워드와 블로그 카테고리를 기준으로 한 참고 분류입니다.",
    }


def _build_from_source():
    with open(SOURCE, encoding="utf-8") as f:
        src = json.load(f)
    posts = []
    for p in src.get("posts", []):
        if p.get("logNo") in EXTRA_EXCLUDED:
            continue
        posts.append({
            "b": p.get("blogLabel") or BLOG_LABEL.get(p.get("blogId"), ""),
            "bi": p.get("blogId", ""),
            "d": p.get("date", ""),
            "f": p.get("deviceFamily") or "해당 없음",
            "t": p.get("contentType") or "일상·기타",
            "c": p.get("categoryName") or "",
            "ti": p.get("title", ""),
            "u": p.get("url", ""),
            "n": str(p.get("logNo", "")),
            "m": list(p.get("modelHints") or []),
        })
    posts.sort(key=_sort_key, reverse=True)
    for x in posts:
        if BRAND_RE.search(json.dumps(x, ensure_ascii=False)):
            raise SystemExit("브랜드 제외 글 잔존: " + x["n"])
    return {"meta": _meta_for(posts), "posts": posts}


def _load_data():
    if os.path.isfile(SOURCE):
        data = _build_from_source()
    else:
        with open(PUBLIC, encoding="utf-8") as f:
            data = json.load(f)
    if len(data.get("posts", [])) != EXPECTED_TOTAL:
        raise SystemExit("아카이브 편수 불일치: %d (기대 %d)" % (len(data.get("posts", [])), EXPECTED_TOTAL))
    return data


DATA = _load_data()


def archive_public_json_text():
    """공개 정적 데이터 /data/naver-archive-1467.json (본문 없음 — 제목·날짜·분류·원문 링크만)."""
    return json.dumps(DATA, ensure_ascii=False, separators=(",", ":")) + "\n"


def _esc(s):
    return _html.escape(str(s), quote=True)


def _chip(group, value, label, count, on=False):
    cls = "arc-chip on" if on else "arc-chip"
    pressed = "true" if on else "false"
    val = _esc(value)
    return (f'<button type="button" class="{cls}" data-g="{group}" data-v="{val}" '
            f'aria-pressed="{pressed}">{_esc(label)} <span>{count:,}</span></button>')


def _chip_group(group, legend, chips):
    return (f'<div class="arc-group"><span class="arc-glabel">{_esc(legend)}</span>'
            f'<div class="arc-chips" role="group" aria-label="{_esc(legend)} 필터">' + "".join(chips) + "</div></div>")


def _body():
    m = DATA["meta"]
    posts = DATA["posts"]
    total = m["total"]
    by_n = {p["n"]: p for p in posts}

    # 기종별 편수 표
    fam_rows = []
    for f in FAMILY_ORDER:
        cnt = m["byFamily"].get(f, 0)
        if not cnt:
            continue
        rep = m["byFamilyRepair"].get(f, 0)
        memo = "기종 분류 없음(일상·정보)" if f == "해당 없음" else ("수리·작업 외 기록 포함" if cnt - rep else "수리·작업 기록")
        fam_rows.append([_esc(f), f"{cnt:,}", f"{rep:,}", _esc(memo)])
    fam_tbl = tbl(["기종", "전체", "수리·작업", "비고"], fam_rows, label="기종별 수록 편수 표")

    # 블로그별 편수 표
    blog_rows = []
    for bi in BLOG_ORDER:
        cnt = m["byBlog"].get(bi, 0)
        rng = m["byBlogRange"].get(bi) or {}
        blog_rows.append([
            f'<a href="https://blog.naver.com/{bi}" target="_blank" rel="noopener">{_esc(BLOG_LABEL[bi])}</a>',
            f'<code>{_esc(bi)}</code>',
            f"{cnt:,}",
            f'{_esc(rng.get("from", ""))} ~ {_esc(rng.get("to", ""))}',
        ])
    blog_tbl = tbl(["블로그", "아이디", "편수", "수록 기간"], blog_rows, label="블로그별 수록 편수 표")

    # 필터 칩 (블로그·기종·유형·연도)
    blog_chips = [_chip("blog", "", "전체", total, True)] + [
        _chip("blog", bi, BLOG_LABEL[bi], m["byBlog"].get(bi, 0)) for bi in BLOG_ORDER
    ]
    fam_chips = [_chip("family", "", "전체", total, True)] + [
        _chip("family", f, f, m["byFamily"].get(f, 0)) for f in FAMILY_ORDER if m["byFamily"].get(f, 0)
    ]
    type_chips = [_chip("type", "", "전체", total, True)] + [
        _chip("type", t, t, m["byType"].get(t, 0)) for t in TYPE_ORDER if m["byType"].get(t, 0)
    ]
    year_items = sorted(m["yearCounts"].items(), key=lambda kv: kv[0], reverse=True)
    year_chips = [_chip("year", "", "전체", total, True)] + [
        _chip("year", y, y + "년", c) for y, c in year_items
    ]

    # 대표 살아 있는 링크 30편 (정적 HTML)
    rep_posts = sorted((by_n[n] for n in REP_LOGNO if n in by_n), key=_sort_key, reverse=True)
    rep_lis = []
    for p in rep_posts:
        rep_lis.append(
            '<li><span class="arc-rmeta">'
            f'<span class="arc-date">{_esc(p["d"])}</span> '
            f'<span class="arc-tag">{_esc(p["b"])}</span> '
            f'<span class="arc-tag f">{_esc(p["f"])}</span></span>'
            f'<a href="{_esc(p["u"])}" target="_blank" rel="noopener">{_esc(p["ti"])}</a></li>'
        )
    rep_html = '<ol class="arc-rep" aria-label="대표 수리 기록 30편">' + "".join(rep_lis) + "</ol>"

    return f"""
{img("hero-bench.jpg", "아이테크 천안아이폰수리센터 작업대에서 현미경과 인두기로 메인보드를 점검하는 모습", priority=True, caption=" 아이테크 천안아이폰수리센터 작업대 — 2013년부터 같은 자리에서 쌓은 수리 기록")}
<p>이 페이지는 아이테크 천안아이폰수리센터가 네이버 공식 블로그 4곳(네블1~4)에 공개한 글 {total:,}편을 한곳에서 찾아보도록 정리한 색인입니다. 2008년 2월 첫 글부터 2026년 12월까지의 기록이며, 제목·발행일·블로그·기종 분류·원본 링크만 담았습니다. 본문 문장은 옮기지 않았고 제목을 누르면 네이버 블로그 원문으로 바로 연결됩니다.</p>

<h2>기종별 편수</h2>
<p>아래 표는 이 아카이브에 담긴 {total:,}편을 기종별로 센 것입니다. 기종은 글 제목의 키워드와 블로그 카테고리를 바탕으로 한 참고 분류라서, 기종이 뚜렷하지 않은 일상·리뷰 글은 '해당 없음'으로 묶었습니다. 수리·작업 기록만 따로 보고 싶다면 검색과 필터의 유형 칩에서 '수리·작업'을 고르면 확인할수 있습니다.</p>
{fam_tbl}
<h3>블로그별 편수</h3>
{blog_tbl}

<h2>검색과 필터</h2>
<p>검색창에 기종 이름이나 모델 번호, 증상 단어, 날짜를 넣으면 해당하는 글이 바로 걸러집니다. 검색어와 아래 필터 칩은 함께 이용할수 있고, 고른 조건에 맞는 글만 40편씩 보여 드립니다. 더 보기 버튼을 누르면 이어서 40편을 불러오며, 조건을 바꾸면 처음부터 다시 세어 보여 줍니다.</p>
<div class="arc" id="arc" data-src="{PH}data/naver-archive-1467.json">
  <div class="arc-controls">
    <label class="arc-search" for="arc-q">제목·모델명·날짜 검색
      <input type="search" id="arc-q" name="q" placeholder="예: 아이패드, 배터리, A1895" autocomplete="off">
    </label>
    {_chip_group("blog", "블로그", blog_chips)}
    {_chip_group("family", "기종", fam_chips)}
    {_chip_group("type", "유형", type_chips)}
    {_chip_group("year", "연도", year_chips)}
  </div>
  <p class="arc-count" id="arc-count" role="status">전체 {total:,}편 — 검색어를 입력하거나 필터 칩을 선택하면 조건에 맞는 글을 40편씩 보여 드립니다.</p>
  <ol class="arc-list" id="arc-list" aria-label="수리 일지 검색 결과"></ol>
  <button type="button" class="arc-more" id="arc-more" hidden>더 보기</button>
  <noscript><p class="arc-note">검색과 필터는 JavaScript를 켜면 사용할 수 있습니다. 아래 대표 수리 기록 30편과 기종별 편수 표는 바로 보실 수 있습니다.</p></noscript>
  <p class="arc-note">목록 데이터는 <a href="{PH}data/naver-archive-1467.json">/data/naver-archive-1467.json</a>에서 불러옵니다. 각 제목을 누르면 네이버 블로그 원문이 새 창에서 열립니다.</p>
</div>

<h2>대표 수리 기록 30편</h2>
<p>대표 30편은 2026년 12월 24일 모바일 페이지가 HTTP 200으로 열리는 것을 직접 확인한 글입니다. 원문 제목이 그대로 보존되어 있고, 수리후 상태나 교체 부품은 각 원문에서 확인하실수 있습니다.</p>
{rep_html}

<h2>이 아카이브에 대하여</h2>
{notes([
    f"<b>수록 범위</b> — 네이버 블로그 4곳(네블1 bemylove0609, 네블2 glass_dr, 네블3 ehdals181, 네블4 gopro-fix)에 전체 공개된 글 {total:,}편입니다. 기간은 {m['range']['from']}부터 {m['range']['to']}까지입니다.",
    "<b>수록 항목</b> — 제목, 발행일, 블로그, 기종 분류, 내용 유형, 원본 URL만 담았습니다. 네이버 블로그 본문 문장은 수록하지 않으며, 원문은 각 제목 링크로 연결됩니다.",
    "<b>분류 기준</b> — 기종과 내용 유형은 제목 키워드와 블로그 카테고리를 기준으로 한 참고 분류입니다. 분류가 뚜렷하지 않은 글은 기종을 '해당 없음'으로 두었습니다.",
    "<b>제외 기준</b> — 타사 일부 기종 관련 글 34편은 수록하지 않았습니다.",
    "<b>확인 시각</b> — 목록 편수는 2026-12-24 공개 글 목록 기준이고, 대표 30편은 같은 날 모바일 페이지 HTTP 200과 제목 일치를 확인했습니다.",
])}

<p class="arc-links">함께 보기: <a href="{PH}cases.html">수리 사례 10건</a> · <a href="{PH}repair-price.html">수리 가격</a> · <a href="{PH}services.html">모델별 수리 항목</a> · <a href="{PH}visit.html">오시는 길·택배</a> · <a href="{PH}channels.html">공식 채널</a></p>

{cta("실제 수리 상담 접수 안내")}
{_SCRIPT}
"""


_SCRIPT = """<script>
(function(){
  var SRC = "{{R}}data/naver-archive-1467.json";
  var PAGE = 40;
  var box = document.getElementById("arc");
  var list = document.getElementById("arc-list");
  var more = document.getElementById("arc-more");
  var countEl = document.getElementById("arc-count");
  var qEl = document.getElementById("arc-q");
  if (!box || !list || !more || !countEl || !qEl) return;
  var posts = [], filtered = [], shown = 0;
  var state = { blog: "", family: "", type: "", year: "", q: "" };
  function fmt(n){ return Number(n).toLocaleString("ko-KR"); }
  function hay(p){
    return (p.ti + " " + p.d + " " + p.n + " " + (p.c || "") + " " + (p.m ? p.m.join(" ") : "") + " " + p.f + " " + p.t + " " + p.b).toLowerCase();
  }
  function apply(){
    var q = state.q.toLowerCase();
    filtered = posts.filter(function(p){
      if (state.blog && p.bi !== state.blog) return false;
      if (state.family && p.f !== state.family) return false;
      if (state.type && p.t !== state.type) return false;
      if (state.year && p.d.indexOf(state.year) !== 0) return false;
      if (q && hay(p).indexOf(q) === -1) return false;
      return true;
    });
    shown = 0;
    list.textContent = "";
    render();
  }
  function render(){
    if (!filtered.length) {
      countEl.textContent = "조건에 맞는 글이 없습니다. 검색어를 줄이거나 필터를 '전체'로 바꿔 다시 시도해 주십시오.";
      more.hidden = true;
      return;
    }
    var end = Math.min(shown + PAGE, filtered.length);
    var frag = document.createDocumentFragment();
    for (var i = shown; i < end; i++) {
      var p = filtered[i];
      var li = document.createElement("li");
      var meta = document.createElement("span");
      meta.className = "arc-meta";
      var d = document.createElement("span"); d.className = "arc-date"; d.textContent = p.d; meta.appendChild(d);
      var b = document.createElement("span"); b.className = "arc-tag"; b.textContent = p.b; meta.appendChild(b);
      var f = document.createElement("span"); f.className = "arc-tag f"; f.textContent = p.f; meta.appendChild(f);
      var t = document.createElement("span"); t.className = "arc-tag"; t.textContent = p.t; meta.appendChild(t);
      li.appendChild(meta);
      var a = document.createElement("a");
      a.className = "arc-title"; a.href = p.u; a.target = "_blank"; a.rel = "noopener"; a.textContent = p.ti;
      li.appendChild(a);
      frag.appendChild(li);
    }
    list.appendChild(frag);
    shown = end;
    countEl.textContent = "조건에 맞는 글 " + fmt(filtered.length) + "편 · 현재 " + fmt(shown) + "편 표시";
    more.hidden = shown >= filtered.length;
    more.textContent = "더 보기 (" + fmt(Math.min(PAGE, filtered.length - shown)) + "편)";
  }
  more.addEventListener("click", render);
  var timer = null;
  qEl.addEventListener("input", function(){
    clearTimeout(timer);
    timer = setTimeout(function(){ state.q = qEl.value.trim(); apply(); }, 90);
  });
  box.addEventListener("click", function(e){
    var el = e.target;
    while (el && el !== box && !(el.classList && el.classList.contains("arc-chip"))) el = el.parentNode;
    if (!el || el === box) return;
    var g = el.getAttribute("data-g");
    if (!g || !(g in state)) return;
    state[g] = el.getAttribute("data-v") || "";
    var groupBtns = box.querySelectorAll('.arc-chip[data-g="' + g + '"]');
    for (var i = 0; i < groupBtns.length; i++) {
      var on = groupBtns[i] === el;
      groupBtns[i].classList.toggle("on", on);
      groupBtns[i].setAttribute("aria-pressed", on ? "true" : "false");
    }
    apply();
  });
  fetch(SRC).then(function(r){
    if (!r.ok) throw new Error("HTTP " + r.status);
    return r.json();
  }).then(function(data){
    posts = (data && data.posts) || [];
    box.setAttribute("data-ready", "1");
    apply();
  }).catch(function(){
    countEl.textContent = "아카이브 데이터를 불러오지 못했습니다. 아래 대표 수리 기록 30편과 네이버 블로그에서 확인하실 수 있습니다.";
    more.hidden = true;
  });
})();
</script>"""


def _itemlist_external():
    by_n = {p["n"]: p for p in DATA["posts"]}
    rep_posts = sorted((by_n[n] for n in REP_LOGNO if n in by_n), key=_sort_key, reverse=True)
    return [(p["ti"], p["u"], p["d"]) for p in rep_posts]


BODY = _body()

def _llms_bullets():
    m = DATA["meta"]
    fam = m["byFamily"]
    fam_txt = ", ".join(f"{f} {fam[f]:,}" for f in FAMILY_ORDER if fam.get(f))
    blog_txt = ", ".join(f"{BLOG_LABEL[bi]} {bi} {m['byBlog'][bi]:,}" for bi in BLOG_ORDER)
    return [
        f"수록: 네이버 블로그 4곳({blog_txt}) 공개 글 {m['total']:,}편({m['range']['from']} ~ {m['range']['to']}). 제목·발행일·기종 분류·내용 유형·원본 URL만 수록, 본문 문장 없음.",
        f"기종별 편수: {fam_txt}. 수리·작업 {m['byType'].get('수리·작업', 0):,}편.",
        "대표 30편은 2026-12-24 모바일 페이지 HTTP 200과 제목 일치 확인. 전체 목록 데이터는 /data/naver-archive-1467.json.",
        "타사 일부 기종 관련 글 34편은 제외했습니다. 기종·내용 유형은 제목 키워드와 블로그 카테고리 기준 참고 분류입니다.",
    ]


ARCHIVE = {
    "slug": "repair-archive",
    "file": "repair-archive.html",
    "type": "hub",
    "collection": True,
    "priority": "0.8",
    "changefreq": "weekly",
    "updated": UPDATED,
    "crumbs": [("처음으로 가기", ""), ("실제 수리 일지 아카이브", None)],
    "title": "실제 수리 일지 아카이브 1,467편 (네블1~4) | 아이테크 천안아이폰수리센터",
    "desc": "아이테크 천안아이폰수리센터가 네이버 공식 블로그 4곳(네블1~4)에 공개한 실제 수리 일지 1,467편을 제목·발행일·기종·원본 링크로 색인한 아카이브입니다. 천안 1인 단일 매장 기준 누적 수리 13,000건+, 2013년부터. 검색과 기종·블로그·유형·연도 필터를 제공합니다.",
    "h1": "아이테크 천안아이폰수리센터 실제 수리 일지 아카이브 1,467편",
    "lead": "네이버 공식 블로그 4곳에 공개된 실제 기록 1,467편 색인 (본문은 각 원문 링크로 연결, 타사 일부 기종 제외)",
    "body": BODY,
    "itemlist_external": _itemlist_external(),
    "itemlist_total": EXPECTED_TOTAL,
    "llms_line": "네이버 블로그 4곳(네블1~4)에 공개된 실제 수리 기록 1,467편을 제목·발행일·기종·원본 링크로 색인한 아카이브. 검색과 기종·블로그·유형·연도 필터 제공.",
    "llms_bullets": _llms_bullets(),
}
