"""LINEスタンプ集のOGP画像（1200x630）を、実物のスタンプ画像とサイトの配色で組み立てる（AI生成なし）。
- 一覧ページ: assets/line-stamps/ogp.png（販売中の商品メイン画像を並べる）
- 商品ページ: assets/line-stamps/<slug>/ogp.png（メイン画像＋収録スタンプ＋商品名・種類・価格）
使い方: python _docs/line-stamps/build_ogp.py   （build_pages.py の前に素材がそろっていること）
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SITE = Path(__file__).resolve().parents[2]
DATA = json.loads((Path(__file__).parent / "products.json").read_text(encoding="utf-8"))
ASSETS = SITE / "assets" / "line-stamps"
W, H = 1200, 630
CREAM = (247, 243, 231)
FOREST = (11, 41, 28)
FOREST_100 = (220, 239, 227)
LINE_GREEN = (4, 124, 53)
FB = r"C:\Windows\Fonts\BIZ-UDGothicB.ttc"
FR = r"C:\Windows\Fonts\BIZ-UDGothicR.ttc"


def font(path, size):
    return ImageFont.truetype(path, size)


def fit_text(d, text, path, size, max_w):
    while size > 18:
        f = font(path, size)
        if d.textlength(text, font=f) <= max_w:
            return f
        size -= 2
    return font(path, size)


def paste_fit(canvas, im, box):
    x0, y0, x1, y1 = box
    im = im.convert("RGBA")
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    sc = min((x1 - x0) / im.width, (y1 - y0) / im.height)
    im = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.Resampling.LANCZOS)
    canvas.alpha_composite(im, (x0 + (x1 - x0 - im.width) // 2, y0 + (y1 - y0 - im.height) // 2))


def pill(d, xy, text, fill, color, f):
    x, y = xy
    tw = d.textlength(text, font=f)
    d.rounded_rectangle([x, y, x + tw + 36, y + 48], radius=24, fill=fill)
    d.text((x + 18, y + 8), text, font=f, fill=color)
    return x + tw + 36 + 12


def list_ogp():
    c = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(c)
    d.rectangle([0, 0, W, 14], fill=LINE_GREEN)
    d.text((64, 70), "EARTHKEY / LINE STICKERS", font=font(FB, 26), fill=FOREST)
    d.text((64, 118), "アースキーの", font=font(FB, 52), fill=FOREST)
    d.text((64, 184), "LINEスタンプ集", font=font(FB, 76), fill=FOREST)
    x = pill(d, (64, 300), f"販売中 {len(DATA['products'])}点", LINE_GREEN, (255, 255, 255), font(FB, 28))
    d.text((64, 380), "クリプトニンジャ・月蝕綺譚・NOA", font=font(FR, 30), fill=FOREST)
    d.text((64, 424), "紹介動画つきで、好きな仲間を探せます。", font=font(FR, 30), fill=FOREST)
    d.text((64, 560), "earthkey.me/line-stamps", font=font(FB, 26), fill=LINE_GREEN)
    picks = [p for p in DATA["products"]][:9]
    gx, gy, cell = 640, 40, 178
    for i, p in enumerate(picks):
        r, col = divmod(i, 3)
        bx, by = gx + col * (cell + 8), gy + r * (cell + 8)
        d.rounded_rectangle([bx, by, bx + cell, by + cell], radius=16, fill=(255, 255, 255))
        paste_fit(c, Image.open(ASSETS / p["slug"] / "main.png"), (bx + 12, by + 12, bx + cell - 12, by + cell - 12))
    out = ASSETS / "ogp.png"
    c.convert("RGB").save(out, optimize=True)
    return out


def product_ogp(p):
    d0 = ASSETS / p["slug"]
    c = Image.new("RGBA", (W, H), CREAM + (255,))
    d = ImageDraw.Draw(c)
    d.rectangle([0, 0, W, 14], fill=LINE_GREEN)
    d.rounded_rectangle([48, 60, 548, 560], radius=28, fill=(255, 255, 255))
    paste_fit(c, Image.open(d0 / "main.png"), (78, 90, 518, 530))
    x0, maxw = 600, 560
    d.text((x0, 70), "LINE STICKER", font=font(FB, 26), fill=LINE_GREEN)
    title = p["title"]
    # 長い商品名は空白で2行に割る
    lines = title.split(" ", 1) if " " in title and d.textlength(title, font=font(FB, 54)) > maxw else [title]
    y = 116
    for ln in lines:
        f = fit_text(d, ln, FB, 56, maxw)
        d.text((x0, y), ln, font=f, fill=FOREST)
        y += f.size + 14
    y += 10
    x = x0
    for t in (p["kind"], f"全{p['count']}種", f"{p['price']}円"):
        x = pill(d, (x, y), t, FOREST_100, FOREST, font(FB, 26))
    y += 76
    thumbs = [d0 / f"s{n}.webp" for n in ("01", "02", "05", "08")]
    thumbs = [t for t in thumbs if t.exists()]
    if thumbs:
        tw = 128
        for i, t in enumerate(thumbs):
            bx = x0 + i * (tw + 10)
            d.rounded_rectangle([bx, y, bx + tw, y + tw], radius=12, fill=(255, 255, 255))
            paste_fit(c, Image.open(t), (bx + 6, y + 6, bx + tw - 6, y + tw - 6))
    else:
        f = font(FR, 26)
        desc = p["desc"]
        line, yy = "", y
        for ch in desc:
            if d.textlength(line + ch, font=f) > maxw:
                d.text((x0, yy), line, font=f, fill=FOREST)
                yy += 40
                line = ch
                if yy > y + 120:
                    break
            else:
                line += ch
        if yy <= y + 120:
            d.text((x0, yy), line, font=f, fill=FOREST)
    d.text((x0, 560), "アースキー｜earthkey.me", font=font(FB, 24), fill=LINE_GREEN)
    out = d0 / "ogp.png"
    c.convert("RGB").save(out, optimize=True)
    return out


def main():
    print(list_ogp())
    for p in DATA["products"]:
        print(product_ogp(p))


if __name__ == "__main__":
    main()
