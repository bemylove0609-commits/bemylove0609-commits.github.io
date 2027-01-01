#!/usr/bin/env python3
"""아이테크 GitHub Pages 서브사이트용 이미지 준비 스크립트.
- 본진(itech-repair.co.kr) 공개 미디어 / 최근 블로그 발행에 쓰인 검증된 사진을 재료로 쓴다.
- 리사이즈 + JPEG 최적화 + EXIF/메타데이터 전부 제거.
- OG 이미지(1200x630) 생성.
"""
import os
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(BASE, "_raw")
OUT = os.path.join(BASE, "images")
os.makedirs(OUT, exist_ok=True)

# (출처 파일, 출력 파일, 최대 너비, 품질)
JOBS = [
    ("107_6CA7A2DB-F9DB-4408-9604-3830A7FAB7AE-78de18fc968042c387049c0e7e6ac759.jpg", "hero-bench.jpg", 1200, 84),
    ("106_P20231104_104547040_83FB85E2-82BB-4378-956A-95F1BD588419-scaled.jpg", "iphone-blue-lines.jpg", 900, 82),
    ("101_P20231104_103615093_F7719FEA-6512-40D9-9710-82E2A1C56211-scaled.jpg", "iphone-blue-screen.jpg", 900, 82),
    ("103_P20231104_103658207_879A230E-C91E-421D-B14B-B19F941F00A4-scaled.jpg", "iphone-opened.jpg", 900, 82),
    ("104_P20231104_103708769_4A6276B1-A0D0-4B3F-A048-D2B124188E60-scaled.jpg", "iphone-battery-inside.jpg", 900, 82),
    ("105_P20231104_103819141_ABCFFCED-E1E8-450C-8DBD-0E14814179D7-scaled.jpg", "iphone-battery-removed.jpg", 900, 82),
    ("102_P20231104_103619987_EE791789-FAE7-4DB0-B8D8-08C84B12FA74-scaled.jpg", "iphone-side-frame.jpg", 900, 82),
    ("089_P20231219_165229629_742BBABC-E523-4680-B977-37B3D6A6B8E4-scaled.jpg", "ipad-broken-glass.jpg", 900, 82),
    ("050_P20231216_134626201_17D7C434-BADA-434D-8F64-63BB27199CE6-scaled.jpg", "ipad-logic-board.jpg", 900, 82),
    ("116_wp-a2436-2.jpg", "ipad-a2436-battery-open.jpg", 900, 82),
    ("117_wp-a2436-3.jpg", "ipad-a2436-battery-cells.jpg", 900, 82),
    ("096_P20240423_130102459_C02DB854-565A-4177-9A26-16D047F23E22-scaled.jpg", "ipad-charging-flex.jpg", 900, 82),
    ("108_P20250923_141035794_3A6D8DD6-749B-458E-8998-CD70836AD915-3efd3eea3176416db37f00acc5dbaf9f.jpg", "macbook-bottom-cover.jpg", 1000, 82),
    ("109_P20250923_141101965_4F964168-7B92-4ABA-AFEE-597E331CED84-4541d63b8bfb4e979fcec276e3b507ab.jpg", "macbook-swollen-battery.jpg", 1000, 82),
    ("113_IMG_2848.jpg", "macbook-battery-open.jpg", 1000, 82),
    ("111_IMG_2843.jpg", "macbook-lid-logo.jpg", 1000, 82),
    ("112_IMG_2847.jpg", "macbook-logic-board.jpg", 1000, 82),
    ("121_wp-gopro10-01-batch.jpg", "gopro-batch.jpg", 1000, 82),
]

LOCAL_JOBS = [
    ("/workspace/work/ipad10-blog/04-taped-front.jpg", "ipad-glass-taped.jpg", 900, 82),
    ("/workspace/work/ipad10-blog/05-glass-lifting.jpg", "ipad-glass-lifting.jpg", 900, 82),
    ("/workspace/work/ipad10-blog/06-internal-battery.jpg", "ipad-internal-battery.jpg", 900, 82),
    ("/workspace/work/gopro12-blog4/02-gopro-rear-opened.jpg", "gopro-rear-opened.jpg", 900, 82),
    ("/workspace/work/gopro12-blog4/04-gopro-wifi-chip-removed.jpg", "gopro-wifi-chip-removed.jpg", 900, 82),
    ("/workspace/work/switch-blog3/01-gamecard-slot-cover.jpg", "switch-gamecard-slot.jpg", 900, 82),
    ("/workspace/work/switch-blog3/05-pin-damage-macro.jpg", "switch-pin-damage.jpg", 900, 82),
    ("/workspace/work/switch-blog3/03-slot-board-back.jpg", "switch-board.jpg", 900, 82),
]


def save_clean(src, dst, maxw, quality):
    im = Image.open(src)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGB")
    elif im.mode != "RGB":
        im = im.convert("RGB")
    if im.width > maxw:
        h = round(im.height * maxw / im.width)
        im = im.resize((maxw, h), Image.LANCZOS)
    # exif/icc 등 어떤 메타데이터도 넘기지 않는다
    im.save(dst, "JPEG", quality=quality, optimize=True, progressive=True)
    return im.size


def make_logos():
    logo = Image.open(os.path.join(RAW, "001_cropped-스크린샷-2023-09-20-오후-3.47.24.png"))
    # 투명 배경 유지 PNG
    logo = logo.convert("RGBA")
    logo.thumbnail((420, 140), Image.LANCZOS)
    logo.save(os.path.join(OUT, "itech-logo.png"), optimize=True)

    icon = Image.open(os.path.join(RAW, "003_cropped-스크린샷-2023-09-20-오후-3.47.35.png")).convert("RGBA")
    icon = icon.resize((192, 192), Image.LANCZOS)
    icon.save(os.path.join(OUT, "itech-icon.png"), optimize=True)
    return logo


def make_og(logo):
    W, H = 1200, 630
    canvas = Image.new("RGB", (W, H), (11, 34, 57))
    # 오른쪽 사진
    photo = Image.open(os.path.join(RAW, "107_6CA7A2DB-F9DB-4408-9604-3830A7FAB7AE-78de18fc968042c387049c0e7e6ac759.jpg")).convert("RGB")
    # 1672x941 → 오른쪽 700x630 크롭
    target_ratio = 720 / H
    sw, sh = photo.size
    if sw / sh > target_ratio:
        nw = int(sh * target_ratio)
        photo = photo.crop(((sw - nw) // 2, 0, (sw + nw) // 2, sh))
    else:
        nh = int(sw / target_ratio)
        photo = photo.crop((0, (sh - nh) // 2, sw, (sh + nh) // 2))
    photo = photo.resize((720, H), Image.LANCZOS)
    canvas.paste(photo, (W - 720, 0))
    d = ImageDraw.Draw(canvas)
    # 왼쪽 패널
    d.rectangle([0, 0, 500, H], fill=(11, 34, 57))
    d.rectangle([0, 0, 500, 8], fill=(1, 112, 185))
    # 로고 (흰 카드에)
    card = Image.new("RGB", (420, 150), (255, 255, 255))
    lg = logo.copy()
    lg.thumbnail((380, 120), Image.LANCZOS)
    card.paste(lg, ((420 - lg.width) // 2, (150 - lg.height) // 2), lg)
    canvas.paste(card, (40, 62))
    try:
        f_big = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf", 40)
        f_mid = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf", 27)
        f_sm = ImageFont.truetype("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf", 23)
    except Exception:
        f_big = f_mid = f_sm = ImageFont.load_default()
    d.text((40, 250), "아이테크", font=f_big, fill=(255, 255, 255))
    d.text((40, 308), "천안아이폰수리센터", font=f_mid, fill=(242, 163, 58))
    d.text((40, 372), "천안 신부동 · 2013년부터 14년 차", font=f_sm, fill=(214, 230, 244))
    d.text((40, 410), "아이폰·아이패드·맥북·고프로·닌텐도 스위치", font=f_sm, fill=(214, 230, 244))
    d.text((40, 448), "침수 · 전원 불량 · 메인보드 · 데이터 복구", font=f_sm, fill=(214, 230, 244))
    d.rectangle([40, 515, 460, 518], fill=(1, 112, 185))
    d.text((40, 535), "010-9090-7382 · 전국 택배 접수", font=f_sm, fill=(255, 255, 255))
    canvas.save(os.path.join(OUT, "og-itech.jpg"), "JPEG", quality=86, optimize=True, progressive=True)


def main():
    logo = make_logos()
    for src, dst, maxw, q in JOBS:
        s = os.path.join(RAW, src)
        if not os.path.exists(s):
            print("MISSING", src)
            continue
        size = save_clean(s, os.path.join(OUT, dst), maxw, q)
        print(dst, size, os.path.getsize(os.path.join(OUT, dst)))
    for src, dst, maxw, q in LOCAL_JOBS:
        if not os.path.exists(src):
            print("MISSING", src)
            continue
        size = save_clean(src, os.path.join(OUT, dst), maxw, q)
        print(dst, size, os.path.getsize(os.path.join(OUT, dst)))
    make_og(logo)
    print("og-itech.jpg", os.path.getsize(os.path.join(OUT, "og-itech.jpg")))
    # EXIF 잔여 확인
    for f in sorted(os.listdir(OUT)):
        im = Image.open(os.path.join(OUT, f))
        exif = im.getexif()
        if exif and len(exif) > 0:
            print("EXIF FOUND:", f, dict(exif))
    print("done")


if __name__ == "__main__":
    main()
