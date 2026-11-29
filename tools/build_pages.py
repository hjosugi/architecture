"""Build the Japanese research site from the same Markdown as the repository."""
from html import escape
import json
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public-site"
REPO = "https://github.com/hjosugi/architecture"
PAGES = {
    "java": ("Java / Spring", "java/README.md"),
    "python": ("Python / FastAPI", "python/README.md"),
    "nextjs": ("TypeScript / Next.js", "typescript/README.md"),
    "patterns": ("ユースケース別の設計", "docs/choices.md"),
    "composition": ("機能の分割と合成", "docs/composition.md"),
    "functional": ("関数型とUseCase", "docs/functional.md"),
    "research": ("論文と企業事例", "docs/evidence.md"),
    "lab": ("実験・検証手順", "docs/lab.md"),
}
BY_PATH = {ROOT / path: slug + ".html" for slug, (_, path) in PAGES.items()}
BY_PATH[ROOT / "README.md"] = "index.html"


def html_link(href, label, extra=""):
    return f'<a href="{escape(href, quote=True)}"{extra}>{escape(label)}</a>'


def text_of(node):
    if isinstance(node, list):
        return "".join(text_of(child) for child in node)
    if not isinstance(node, dict):
        return ""
    if node["t"] == "Str":
        return node["c"]
    if node["t"] in ("Space", "SoftBreak"):
        return " "
    if node["t"] == "Code":
        return node["c"][1]
    return text_of(node.get("c", []))


def transition_table(code):
    rows = []
    for line in code.splitlines()[1:]:
        if not line.strip():
            continue
        match = re.fullmatch(r"\s*(\[\*\]|\w+) --> (\w+)(?: : (.*))?\s*", line)
        if not match:
            raise ValueError(f"Unsupported state transition: {line}")
        before, after, event = match.groups()
        rows.append(f'<tr><td>{escape(before) if before != "[*]" else "開始"}</td>'
                    f'<td>{escape(event or "受付")}</td><td>{escape(after)}</td></tr>')
    return ('<table><caption>注文確定の状態遷移</caption><thead><tr><th>現在</th><th>条件・操作</th>'
            '<th>次の状態</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>')


def transform(node, source, headings):
    if isinstance(node, list):
        return [transform(child, source, headings) for child in node]
    if not isinstance(node, dict):
        return node
    kind = node.get("t")
    if kind == "Header":
        level, attributes, title = node["c"]
        if level == 2:
            headings.append((attributes[0], text_of(title)))
    if kind == "CodeBlock" and "mermaid" in node["c"][0][1]:
        return {"t": "RawBlock", "c": ["html", transition_table(node["c"][1])]}
    if kind == "Link":
        _, label, target = node["c"]
        url = urlsplit(target[0])
        if url.hostname in ("localhost", "127.0.0.1"):
            return {"t": "Code", "c": [["", [], []], text_of(label) + " (" + target[0] + ")"]}
        if not url.scheme and not url.netloc and url.path:
            local = (source.parent / url.path).resolve()
            if not local.exists():
                raise ValueError(f"Broken link from {source}: {target[0]}")
            mode = "tree" if local.is_dir() else "blob"
            path = quote(local.relative_to(ROOT).as_posix())
            target[0] = BY_PATH.get(local, f"{REPO}/{mode}/main/{path}")
            if url.fragment:
                target[0] += "#" + url.fragment
    return {key: transform(value, source, headings) for key, value in node.items()}


def render_markdown(path):
    ast = json.loads(subprocess.check_output(["pandoc", "-f", "gfm", "-t", "json", str(path)]))
    headings = []
    ast = transform(ast, path, headings)
    body = subprocess.check_output(["pandoc", "-f", "json", "-t", "html5", "--wrap=none"],
                                   input=json.dumps(ast).encode()).decode()
    return body, headings


def navigation(current):
    def group(keys):
        return "".join(html_link(slug + ".html", PAGES[slug][0],
                                 ' aria-current="page"' if current == slug else "") for slug in keys)
    return ('<nav class="sections" aria-label="ガイド一覧"><h2>言語別の実装</h2>'
            + group(list(PAGES)[:3]) + '<h2>設計と調査</h2>' + group(list(PAGES)[3:]) + '</nav>')


def layout(title, content):
    return f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}｜アプリケーション設計ノート</title><link rel="stylesheet" href="style.css"></head>
<body><a class="skip" href="#main">本文へ移動</a>
<header class="mast"><div><a class="brand" href="index.html">アプリケーション設計ノート</a>
<nav aria-label="主要ナビゲーション"><a href="research.html">論文・企業事例</a><a href="{REPO}">GitHub ↗</a></nav></div></header>
{content}
<footer><div><a href="index.html">アプリケーション設計ノート</a><span>調査日 2026年11月29日</span><a href="{REPO}">ソースコード ↗</a></div></footer></body></html>'''


def home():
    cards = [
        ("java", "Java", "Spring", "JdbcClient、sealed型による返金判断、Spring Modulithによる境界の検証。"),
        ("python", "Python", "FastAPI", "関数で書くUseCase、SQLiteのロールバック、54件の操作履歴。"),
        ("nextjs", "TypeScript", "Next.js", "Server Action、結果型による表示、2種類のAPIを使うブラウザー試験。"),
    ]
    language_links = "".join(f'<a class="card {key}" href="{key}.html"><span class="arrow" aria-hidden="true">↗</span>'
                             f'<h3>{lang}</h3><span class="framework">{fw}</span><p>{detail}</p></a>'
                             for key, lang, fw, detail in cards)
    topics = [
        ("patterns", "ユースケースで設計を選ぶ", "CRUD、一覧、決済、モジュール間通知など10ケースの利点と代価。"),
        ("composition", "注文・在庫・決済を組み合わせる", "公開API、イベント、Saga、Queryを同じcheckoutで比較。"),
        ("functional", "Mockが増えたServiceを分ける", "取消だけにUseCaseを置く判断と、関数型を含む14手法の選び方。"),
        ("research", "論文と企業事例を読む", "2026年のDDD・API検査・障害回復の研究とGoogle、Netflix、Shopifyの実践。"),
        ("lab", "実験を再現する", "4種類の予約実装、並行再送、外部決済の応答喪失、ブラウザーE2E。"),
    ]
    research_links = "".join(f'<a class="topic" href="{key}.html"><div><h3>{name}</h3><p>{details}</p></div>'
                             '<span aria-hidden="true">→</span></a>' for key, name, details in topics)
    return f'''<main id="main" class="home"><header class="intro"><div><h1>業務から選ぶ<br>アプリケーション設計</h1>
    <p>研修予約と教材注文を題材に、シンプルなCRUDから、返金や決済の再試行までを実装で比べる。</p></div>
    <aside class="example"><h2>1,001円の教材注文を取り消す</h2>
    <dl><div><dt>注文後24時間未満</dt><dd>1,001<small>円</small></dd></div>
    <div><dt>24時間以降</dt><dd>800<small>円</small></dd></div>
    <div><dt>発送済み</dt><dd>取消不可</dd></div></dl>
    <a href="functional.html">返金の条件と再送の扱いを読む →</a></aside></header>
    <section aria-labelledby="by-lang"><h2 id="by-lang">言語別の実装</h2><div class="cards">{language_links}</div></section>
    <section aria-labelledby="by-topic"><h2 id="by-topic">設計と調査</h2><div class="topics">{research_links}</div></section></main>'''


def main():
    OUT.mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "tools/pages.css", OUT / "style.css")
    (OUT / ".nojekyll").touch()
    (OUT / "index.html").write_text(layout("言語別の実装と調査", home()), encoding="utf-8")
    for slug, (title, path) in PAGES.items():
        body, headings = render_markdown(ROOT / path)
        links = "".join(html_link("#" + anchor, label) for anchor, label in headings)
        contents = f'<details class="toc"><summary>このページの目次</summary><nav>{links}</nav></details>'
        article = (f'<main id="main" class="reader"><aside>{navigation(slug)}</aside><article>'
                   f'{body.replace("</h1>", "</h1>" + contents, 1)}'
                   f'<p class="source">{html_link(REPO + "/blob/main/" + path, "GitHubでこの原稿を開く ↗")}</p>'
                   '</article></main>')
        (OUT / (slug + ".html")).write_text(layout(title, article), encoding="utf-8")


if __name__ == "__main__":
    main()
