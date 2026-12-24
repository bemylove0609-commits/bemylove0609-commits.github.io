마지막 수정일: 2026-12-24

# 아이테크 천안아이폰수리센터 — GitHub Pages 안내 서브사이트

천안 신부동 '아이테크 천안아이폰수리센터'의 AEO/GEO용 정적 안내 사이트입니다.
이 저장소는 **판단 기준·이동 안내·전국 택배·보증 기준·수리 사례 10건·기종별 대략 수리 가격표**를 다루고, 그 밖의 실제 수리 사례·접수는 본진 WordPress(https://itech-repair.co.kr/)에 있습니다. 수리 가격 페이지(`repair-price.html`)의 가격 범위는 본진 공식 홈페이지 수리 비용 안내(https://itech-repair.co.kr/repair-price/, 기준일 2026-12-19)를 출처 표기와 함께 그대로 인용한 것입니다. 본진은 읽기 전용으로만 참고했으며 이 저장소에서 본진을 수정하지 않습니다.

- 라이브: https://bemylove0609-commits.github.io/
- 저장소: https://github.com/bemylove0609-commits/bemylove0609-commits.github.io
- GitHub Pages: 계정 루트 User Site, `main` 브랜치 `/` 루트, `.nojekyll` 사용 (이전 프로젝트 주소는 새 루트로 리디렉션)

## 파일 구성

| 경로 | 내용 |
|---|---|
| `index.html` 외 `*.html` | 안내 페이지 54장 (루트 평면, 슬러그 규칙 유지) |
| `404.html` | 없는 주소 안내 (`noindex, follow`) |
| `robots.txt` · `robots-ai.txt` | 검색·AI 크롤러 허용 목록(봇 20종 + `*`) |
| `llms.txt` · `llms-full.txt` · `llm.txt` | AI용 요약 / 전 페이지 요약 / 영문 축약 |
| `ai.txt` · `ai.json` · `identity.json` · `brand.txt` · `faq-ai.txt` · `developer-ai.txt` | 허용·금지, 매장 신원, 표기 규칙, 사전 답변, 기술 문맥 |
| `sitemap.xml` · `feed.xml` | 사이트맵 53개(본진에 canonical을 양보한 `repair-price.html` 제외) / RSS 2.0 54개 |
| `data/itech-store.json` | 매장 사실 단일 원본 (전화·주소·영업시간·정책·채널) |
| `data/itech-places.csv` | 매장·주변 거점 좌표 |
| `data/itech-pages.json` | 페이지 인벤토리 53장 (사이트맵과 동일 — 본진에 canonical을 양보한 `repair-price.html` 제외, 빌드 시 content_*.py에서 생성) |
| `data/naver-archive-1467.json` | 실제 수리 일지 아카이브 목록 데이터 1,467편 (제목·발행일·기종·원문 링크만, 본문 없음) |
| `assets/style.css` | 단일 스타일시트 (외부 라이브러리 없음) |
| `images/` | 본인 촬영·본진 공개 미디어 재활용 사진 (EXIF 제거, 리사이즈 최적화) |
| `build.py` | `data/itech-store.json` + `content_*.py` → HTML·기계판독 파일 일괄 생성 |
| `validate_site.py` | 구조·링크·이미지·JSON/XML·금지 문자열·문체 검증 |
| `prepare_images.py` | 이미지 리사이즈·EXIF 제거·OG 이미지 생성 스크립트 |
| `284c67d018fbbe5f6ac614f0ef14a08c.txt` | IndexNow 키 문서 |

## 빌드·검증

```bash
python3 prepare_images.py   # 이미지 재생성 (필요할 때만)
python3 build.py            # 전체 산출물 생성
python3 validate_site.py    # 검증 (실패 시 exit 1)
```

## 배포

GitHub Pages가 `main` 브랜치 루트(`/`)를 서비스합니다. 수정 후 커밋·푸시하면 1~2분 안에 반영됩니다.

```bash
git add -A && git commit -m "..." && git push origin main
```

## 규칙

- 본진 WordPress(`itech-repair.co.kr`)의 문장을 그대로 옮기지 않습니다. 사실만 참고해 새로 씁니다. **예외:** `repair-price.html`의 가격표와 안내 문구만 사용자 지시로 본진 가격표 원문을 출처와 함께 그대로 인용합니다.
- 개인 번호·집 주소·가족 정보·기기 시리얼 번호를 넣지 않습니다. 매장 공식 번호 010-9090-7382, 카카오톡 상담 itech7787만 씁니다.
- 수리 금액은 `repair-price.html`에 한해 본진 공식 가격표 원문을 출처와 함께 인용하며, 임의 금액·가짜 후기·가짜 수치·애플 공인점 표현을 넣지 않습니다.
- 새 페이지를 추가하면 `content_*.py`에 페이지를 넣고 `build.py`를 다시 돌린 뒤 `validate_site.py`를 통과시킵니다. sitemap·feed·llms.txt·data/itech-pages.json은 자동 갱신됩니다.
