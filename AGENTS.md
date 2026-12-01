# EKLP（earthkey.me）作業メモ

## 🔴 公開は push ではなく deploy（2026-12-01 記入）

- earthkey.me は **Cloudflare Workers の静的アセット**で配信している（`wrangler.jsonc`）。GitHub へ push しただけでは公開されない（2026-10 と 2026-12-01 の2回、push 後も旧版のままだった）。
- 公開の手順:
  1. `git status --short` が空であることを確認する。deploy は作業フォルダ全体を送るので、未コミットの変更や未公開のコミットがあれば一緒に出る。範囲は `git log` で確かめる
  2. 対象をパス指定でコミットして push する
  3. `npx wrangler deploy` を実行する。Claude Code の自動承認では止まるため、本人がチャットの入力欄で `! cd /c/Users/whati/AI-Tool/Antigravity/EKLP && npx wrangler deploy` を実行する
  4. 公開URLを curl で確かめる（200 と新版の文言）。`about.html` は `/about` へ 307 で転送されるのが正常
- `_docs/`・`AGENTS.md`・`worker/` などは `.assetsignore` で配信から外れている。
- CSS を変えたら、読み込むページの `style.css?v=YYYYMMDD` の版番号を上げる（ブラウザが古いCSSを使い続けるのを防ぐ。2026-12-01 に実際に起きた）。

## カードの作り（2026-12-01）

- 行き先が1つのカードは、外枠を `<a class="card ... card-link-all">` にして、カード全体を押せるようにする。中のリンクは見た目だけの `<span>` にする（リンクの中にリンクを入れるのはHTMLとして不正）。リンクが複数あるカードはそのまま残す。
- LINEスタンプの一覧は `line-stamps/`。商品データの正本は `_docs/line-stamps/products.json`、ページの生成は `_docs/line-stamps/build_pages.py`。
