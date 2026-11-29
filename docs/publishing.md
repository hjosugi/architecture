# 調査サイトを更新する

このサイトは [MkDocs](https://www.mkdocs.org/) と [Material for MkDocs](https://squidfunk.github.io/mkdocs-material/) で生成する。原稿はリポジトリの Markdown に置き、`main` への push で GitHub Actions が `site/` を作って GitHub Pages に配信する。検索は MkDocs の `search` プラグインが日本語・英語で行う。

## 原稿の置き場所

| 原稿 | 役割 |
| --- | --- |
| `README.md` | サイトのホーム。ビルド時に `docs/index.md` へ変換する |
| `docs/*.md` | アプリケーション設計の記事 |
| `docs/fcis/*.md` | Functional Core / Imperative Shell と Functional DDD |
| `docs/dop/*.md` | Data-Oriented Programming |
| `docs/languages/*.md` | 言語別ガイド。`java/README.md` などから生成する |
| `java/`、`python/`、`typescript/`、`qa/` | 実行するコードと検証スクリプト |

`tools/sync_docs.py` が Markdown のリンクをサイト向けに整え、言語別ガイドを `docs/languages/` に写す。コードへのリンクは GitHub の `blob/main` を指すため、サイトと GitHub のどちらでも開ける。

## ローカルで確認する

Nix を使う場合は `nix develop` のあとで次を実行する。Python を直接使う場合は `python -m pip install -r requirements-docs.txt` を先に実行する。

```bash
python tools/sync_docs.py
mkdocs serve
```

`http://127.0.0.1:8000` でプレビューできる。公開前に静的な HTML を確認するときは `mkdocs build` を実行し、`site/` を開く。

## 公開の仕組み

`.github/workflows/pages.yml` が次の順に処理する。

1. `requirements-docs.txt` から MkDocs を入れる
2. `python tools/sync_docs.py` で言語別ガイドを同期する
3. `mkdocs build` で `site/` を作る
4. `actions/upload-pages-artifact` と `actions/deploy-pages` で配信する

GitHub のリポジトリ設定では、Pages の公開元を **GitHub Actions** にする。以前の `gh-pages` ブランチ方式は使わない。`mkdocs.yml` の `site_url` は `https://hjosugi.github.io/architecture/` を指している。

## 原稿を増やすとき

1. `docs/` に Markdown を追加する
2. `mkdocs.yml` の `nav` にページを追加する
3. 内部リンクは `../` ではなく、`docs/` からの相対パス（`fcis/index.md` など）で書く
4. コードを指す場合は `https://github.com/hjosugi/architecture/blob/main/...` を使う

見出しは `##` から始め、ページの `#` は 1 つにする。表とコードブロックはそのまま検索対象になる。
