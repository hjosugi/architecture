"""Generate the MkDocs sources from the repository's Markdown.

The lab keeps one copy of each guide:

* ``README.md`` at the root is the home page.
* ``java/README.md``, ``python/README.md`` and ``typescript/README.md`` are the
  language guides.
* ``docs/*.md`` are the application-design articles.

MkDocs only reads ``docs/``. This script rewrites links so the same Markdown
works on GitHub and on the published site, and copies the language guides into
``docs/languages/``. It is idempotent and safe to run before every build.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
BLOB = "https://github.com/hjosugi/architecture/blob/main"

ARTICLES = ["choices", "composition", "evidence", "functional", "lab"]
LANGUAGES = {
    "java": ("java/README.md", "java/"),
    "python": ("python/README.md", "python/"),
    "typescript": ("typescript/README.md", "typescript/"),
}


def rewrite(text, rules):
    for pattern, replacement in rules:
        text = re.sub(pattern, replacement, text)
    return text


def rewrite_article(text):
    # Cross-page guides first, then source-code links.
    text = text.replace("](../java/README.md)", "](languages/java.md)")
    text = text.replace("](../python/README.md)", "](languages/python.md)")
    text = text.replace("](../typescript/README.md)", "](languages/typescript.md)")
    for top in ("java", "python", "typescript", "qa"):
        text = text.replace(f"](../{top}/", f"]({BLOB}/{top}/")
    return text


def rewrite_language(text, prefix):
    # Links inside a language README are relative to that language directory.
    for local in ("src/", "api/", "app/", "test/", "payment-provider/"):
        text = text.replace(f"]({local}", f"]({BLOB}/{prefix}{local}")
    text = text.replace("](../qa/", f"]({BLOB}/qa/")
    return text


def build_home():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for name in ("java", "python", "typescript", "rust", "go"):
        text = text.replace(f"]({name}/README.md)", f"](languages/{name}.md)")
    text = text.replace("](docs/", "](")
    return text


def build_article(name):
    path = DOCS / f"{name}.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(rewrite_article(text), encoding="utf-8")


def build_language(name):
    source, prefix = LANGUAGES[name]
    text = (ROOT / source).read_text(encoding="utf-8")
    text = rewrite_language(text, prefix)
    note = (
        f"> このページはリポジトリの "
        f"[`{source}`]({BLOB}/{source}) をサイト用に整形したものです。\n\n"
    )
    DOCS.joinpath("languages").mkdir(exist_ok=True)
    (DOCS / "languages" / f"{name}.md").write_text(note + text, encoding="utf-8")


def main():
    (DOCS / "languages").mkdir(exist_ok=True)
    (DOCS / "index.md").write_text(build_home(), encoding="utf-8")
    for name in ARTICLES:
        build_article(name)
    for name in LANGUAGES:
        build_language(name)


if __name__ == "__main__":
    main()
