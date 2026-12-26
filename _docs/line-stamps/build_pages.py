"""LINEスタンプ集（/line-stamps/）の一覧ページと商品ページを products.json から作る。
- 素材: assets/line-stamps/<slug>/main.png（LINE STOREの商品画像をローカルへ保存）・promo.mp4（紹介動画を Web 向けに縮小）・s01〜s06.webp（クリスマス編は申請ZIPから）
- 紹介動画の元ファイルが無い商品は、ページに「紹介動画は準備中」と出す（ページは作る）
- LINE STOREは iframe 埋め込み不可（x-frame-options: SAMEORIGIN・2026-12-01確認）なので、右側は販売パネル＋LINE STOREへのボタン
使い方: python _docs/line-stamps/build_pages.py [--skip-media]
"""
import html
import json
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SITE = Path(__file__).resolve().parents[2]
DATA = json.loads((Path(__file__).parent / "products.json").read_text(encoding="utf-8"))
ASSETS = SITE / "assets" / "line-stamps"
PAGES = SITE / "line-stamps"
SKIP_MEDIA = "--skip-media" in sys.argv
# 公式LINE（2026-12-14 本人決定：スタンプ集に「新作のお知らせ」の入口として置く）
LINE_OA = "https://lin.ee/yNWKHL4"
CSS_VER = "20261214"
PREVIEW_IDS = ["01", "02", "05", "08", "12", "16"]

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Zen+Kaku+Gothic+New:wght@400;500;700&family=Zen+Maru+Gothic:wght@500;700;900&display=swap" rel="stylesheet">')


def e(s):
    return html.escape(str(s), quote=True)


def store_url(p):
    return f"https://line.me/S/sticker/{p['id']}"


def credit(p):
    if p["slug"].startswith("noa"):
        return ("あけじまDさんの作品「NOA / Ninja Otome by Akezie」を題材にした非公式ファンアートです。"
                "作者から商用利用できることを直接確認しています。")
    if p["slug"].startswith("kitan"):
        return ("CryptoNinjaの外伝「月蝕綺譚」の御霊たちを描いた、アースキーによる非公式ファンアートです。"
                "月蝕綺譚・CryptoNinjaの二次創作ガイドラインに沿って制作しています。")
    return "アースキーが画像生成AIを使って制作した、NinjaDAO「CryptoNinja」の非公式ファンアートです。"


def build_media(p):
    d = ASSETS / p["slug"]
    d.mkdir(parents=True, exist_ok=True)
    main = d / "main.png"
    if not main.exists() and p.get("zip") and Path(p["zip"]).exists():
        with zipfile.ZipFile(p["zip"]) as z:
            main.write_bytes(z.read("main.png"))
    if not main.exists():
        url = f"https://stickershop.line-scdn.net/stickershop/v1/product/{p['id']}/LINEStorePC/main.png"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        main.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    if p.get("zip") and Path(p["zip"]).exists():
        with zipfile.ZipFile(p["zip"]) as z:
            for n in PREVIEW_IDS:
                out = d / f"s{n}.webp"
                if not out.exists():
                    tmp = d / f"_s{n}.png"
                    tmp.write_bytes(z.read(f"{n}.png"))
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-q:v", "90", str(out)], check=True)
                    tmp.unlink()
    src = Path(p.get("video_src", ""))
    video = d / "promo.mp4"
    poster = d / "poster.webp"
    if not src.is_file():
        # 2026-12-07: 元動画の移動で video_src が切れ、旧版が黙って残り続けた。切れたら必ず知らせる
        print(f"WARNING video_src が見つからない（{p['slug']}）: {src}")
    if src.exists() and (not video.exists() or src.stat().st_mtime > video.stat().st_mtime):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", "scale=720:-2", "-c:v", "libx264",
                        "-preset", "slow", "-crf", "26", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
                        "-movflags", "+faststart", str(video)], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "2", "-i", str(video), "-frames:v", "1", "-q:v", "85", str(poster)], check=True)


def header(depth):
    up = "../" * depth
    cur = ' aria-current="page"' if depth == 1 else ""
    return (f'<a class="skip-link" href="#main">本文へ</a><header class="stamp-header">'
            f'<a href="/" class="stamp-brand">アースキー<span>作品と創作</span></a>'
            f'<nav aria-label="メインナビゲーション"><a href="/">Home</a><a href="/works/">Works</a>'
            f'<a href="/line-stamps/"{cur}>LINEスタンプ集</a></nav></header>')


def head(title, desc, canonical, og_image, depth):
    up = "../" * depth
    return (f'<!DOCTYPE html><html lang="ja"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{canonical}">'
            f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">'
            f'<meta property="og:type" content="website"><meta property="og:url" content="{canonical}">'
            f'<meta property="og:image" content="{og_image}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">'
            f'<link rel="stylesheet" href="{up}style.css"><link rel="stylesheet" href="{up}line-stamps/style.css?v={CSS_VER}">{FONTS}</head>')


def video_block(p, has_video):
    if not has_video:
        return '<div class="promo-video promo-video--pending"><p>紹介動画は準備中です。</p></div>'
    note = f'<p class="video-note">声：{e(p.get("voices_of", "月蝕綺譚の"))}{e(p["voices"])}（合成音声・二次創作）</p>' if p.get("voices") else ""
    return (f'<div class="promo-video"><video controls playsinline preload="metadata" '
            f'poster="../../assets/line-stamps/{p["slug"]}/poster.webp" width="720" height="1280">'
            f'<source src="../../assets/line-stamps/{p["slug"]}/promo.mp4" type="video/mp4">'
            f'お使いのブラウザでは動画を再生できません。</video>{note}</div>')


def product_page(p, has_video, has_previews):
    title = f"{p['title']} | LINEスタンプ | アースキー"
    canonical = f"https://earthkey.me/line-stamps/{p['slug']}/"
    og = f"https://earthkey.me/assets/line-stamps/{p['slug']}/ogp.png"
    prev = ""
    if has_previews:
        prev = '<ul class="sticker-preview" aria-label="収録スタンプの一部">' + "".join(
            f'<li><img src="../../assets/line-stamps/{p["slug"]}/s{n}.webp" width="160" height="160" loading="lazy" alt="{e(p["title"])}のスタンプ{int(n)}"></li>'
            for n in PREVIEW_IDS) + "</ul>"
    body = (f'<body class="stamp-page">{header(2)}<main id="main">'
            f'<nav class="breadcrumb" aria-label="パンくず"><a href="../">LINEスタンプ集</a><span aria-hidden="true">/</span><span>{e(p["title"])}</span></nav>'
            f'<div class="product-layout">{video_block(p, has_video)}'
            f'<section class="store-panel" aria-labelledby="pt"><img class="store-main" src="../../assets/line-stamps/{p["slug"]}/main.png" width="240" height="240" alt="{e(p["title"])}のメイン画像">'
            f'<p class="eyebrow">LINE STICKER</p><h1 id="pt">{e(p["title"])}</h1>'
            f'<ul class="spec"><li>{e(p["kind"])}</li><li>全{p["count"]}種</li><li>{p["price"]}円</li></ul>'
            f'<p class="store-desc">{e(p["desc"])}</p>{prev}'
            f'<a class="line-button" href="{store_url(p)}" target="_blank" rel="noopener noreferrer">LINE STOREで買う <span aria-hidden="true">↗</span><span class="sr-only">（新しいタブ）</span></a>'
            f'<p class="store-note">購入・ダウンロードはLINE STOREで行います。価格はLINE STOREの表示が正です。</p>'
            f'<p class="oa-inline">新作スタンプのお知らせは<a href="{LINE_OA}" target="_blank" rel="noopener noreferrer">公式LINE<span class="sr-only">（新しいタブ）</span></a>で届けます。</p></section></div>'
            f'<aside class="fan-note"><p>{e(credit(p))}</p></aside></main>'
            f'<footer class="stamp-footer"><a href="../">LINEスタンプ集へ戻る</a><a href="/">アースキー / earthkey.me</a></footer></body></html>')
    return head(title, p["desc"], canonical, og, 2) + body


def list_page(status):
    title = "LINEスタンプ集 | アースキー"
    desc = f"アースキー制作のLINEスタンプ{len(DATA['products'])}点。クリプトニンジャ・月蝕綺譚・NOAのファンアートスタンプを、紹介動画つきで紹介します。"
    sec = []
    for g in DATA["groups"]:
        items = [p for p in DATA["products"] if p["group"] == g["id"]]
        cards = "".join(
            f'<li class="stamp-card"><a href="{p["slug"]}/"><img src="../assets/line-stamps/{p["slug"]}/main.png" width="240" height="240" loading="lazy" alt="">'
            f'<strong>{e(p["title"])}</strong><span>{e(p["kind"])}・全{p["count"]}種・{p["price"]}円</span>'
            f'<em>{"紹介動画を見る" if status[p["slug"]] else "くわしく見る"}</em></a></li>' for p in items)
        sec.append(f'<section class="stamp-group" id="{g["id"]}" aria-labelledby="g-{g["id"]}"><div class="group-heading">'
                   f'<h2 id="g-{g["id"]}">{e(g["title"])}</h2><p>{e(g["lead"])}</p></div><ul class="stamp-grid">{cards}</ul></section>')
    nav = "".join(f'<a href="#{g["id"]}">{e(g["title"])}</a>' for g in DATA["groups"])
    body = (f'<body class="stamp-page">{header(1)}<main id="main"><section class="list-hero"><p class="eyebrow">EARTHKEY / LINE STICKERS</p>'
            f'<h1>好きな仲間を、<br>いつもの会話に。</h1><p>アースキーが制作した、販売中のLINEスタンプ{len(DATA["products"])}点。'
            f'気になるスタンプを選ぶと、紹介動画とLINE STOREへの入口が並んだページが開きます。</p>'
            f'<nav class="group-nav" aria-label="種類から選ぶ">{nav}</nav></section>'
            '<section class="stamp-group" id="making" aria-labelledby="making-title">'
            '<div class="group-heading"><h2 id="making-title">クリスマス編ができるまで</h2></div><div class="product-copy">'
            '<p>髪の色や目の形、いつも身につけている小物。CryptoNinjaのキャラクターを一人ずつ画像で確認し、私が特徴を言葉にして、自分用のプロンプト集にまとめました。</p>'
            '<p>クリスマス編では、髪型や小物はそのままに、みんなをサンタ姿にするよう指示しました。AIはスタンプ制作の手順をまとめたスキルをもとに、絵を生成し、背景を透過してセリフを入れ、申請用のファイルにまとめました。</p>'
            '<p>最後はAIがブラウザを操作して、LINE Creators Marketに7セットを登録。審査のリクエストまで任せました。</p></div>'
            '</section>'
            f'{"".join(sec)}'
            f'<section class="oa-panel" aria-labelledby="oa-h"><h2 id="oa-h">新作スタンプのお知らせを受け取る</h2>'
            f'<p>新しいスタンプが出たら、公式LINEでお知らせします。</p>'
            f'<a class="line-button" href="{LINE_OA}" target="_blank" rel="noopener noreferrer">公式LINEを友だち追加 <span aria-hidden="true">↗</span><span class="sr-only">（新しいタブ）</span></a></section>'
            f'<aside class="fan-note"><p>いずれも非公式のファンアートです。クリプトニンジャ（NinjaDAO）・月蝕綺譚・NOA（あけじまDさん）の各ガイドラインに沿って制作しています。</p>'
            f'<p>商品の内容・販売条件は各LINE STOREの商品ページでご確認ください。</p></aside></main>'
            f'<footer class="stamp-footer"><a href="/works/">作品一覧へ戻る</a><a href="/">アースキー / earthkey.me</a></footer></body></html>')
    return head(title, desc, "https://earthkey.me/line-stamps/",
                "https://earthkey.me/assets/line-stamps/ogp.png", 1) + body


def main():
    status = {}
    for p in DATA["products"]:
        if not SKIP_MEDIA:
            build_media(p)
        d = ASSETS / p["slug"]
        has_video = (d / "promo.mp4").exists()
        has_prev = all((d / f"s{n}.webp").exists() for n in PREVIEW_IDS)
        status[p["slug"]] = has_video
        out = PAGES / p["slug"]
        out.mkdir(parents=True, exist_ok=True)
        (out / "index.html").write_text(product_page(p, has_video, has_prev), encoding="utf-8")
        print(f"{p['slug']}: video={has_video} previews={has_prev}")
    (PAGES / "index.html").write_text(list_page(status), encoding="utf-8")
    print("list page written;", sum(status.values()), "/", len(status), "with video")


if __name__ == "__main__":
    main()
