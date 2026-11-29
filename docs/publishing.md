# 調査サイトを更新する

原稿は各言語のREADMEと `docs/*.md` にある。実装・原稿は `main`、生成した静的HTMLは `gh-pages` のルートに置く。GitHub Pagesの公開元は「Deploy from a branch」→「gh-pages / (root)」。ページ間とCSSのリンクは相対パスを使い、リポジトリ配下でも動作する。[GitHub Pages公式](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

Python 3.12とPandoc 3で、リポジトリのルートから以下を実行する。`public-site` にHTML、CSS、`.nojekyll`ができる。ローカルで開くには `http://127.0.0.1:8000` にアクセスする。公開する対象は読み物と実装へのリンク。Spring、FastAPI、決済シミュレーターはローカル実験として動作する。

```bash
python tools/build_pages.py
python -m http.server --bind 127.0.0.1 --directory public-site 8000
```

原稿をmainに反映後、既存の公開ブランチに生成物を反映する一例。新しい一時ディレクトリを使い、別の作業中のチェックアウトに影響させず、通常のfast-forwardで公開する。ページを廃止したときは公開ブランチ側でも該当する生成ファイルを削除する。

```bash
pages_dir="$(mktemp -d)"
git fetch origin gh-pages
git worktree add --detach "$pages_dir" origin/gh-pages
cp -a public-site/. "$pages_dir/"
git -C "$pages_dir" add -A
git -C "$pages_dir" commit -m "Publish architecture guide"
git -C "$pages_dir" push origin HEAD:gh-pages
git worktree remove "$pages_dir"
```
