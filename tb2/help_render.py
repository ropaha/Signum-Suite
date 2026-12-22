"""Render the offline help bundle from repository sources (development/build only)."""
from html import escape
from pathlib import Path
import re
import shutil

import markdown
from markdown.extensions.toc import slugify_unicode

from .version import APP_VERSION

ROOT = Path(__file__).resolve().parent.parent
GUIDE = re.compile(r"signum-(?:textfinder|textcounter|analyzer|settings|formats|suite|resources)-([a-z]{2,3}(?:-[a-zA-Z]{2})?)\.md")


def navigation(relative, language, sources):
    """Build shared navigation without changing the Markdown sources."""
    prefix = "../" if relative.parent == Path("docs") else ""
    if relative.name == "CHANGELOG.md":
        return ('<nav class="help-nav" aria-label="Dokumentation / Documentation">'
                '<a href="docs/signum-suite-de.html">Inhaltsverzeichnis</a>'
                '<a href="docs/signum-suite-en.html" lang="en">Contents (English)</a></nav>')
    german = language == "de"
    other = "en" if german else "de"
    label = "Inhaltsverzeichnis" if german else "Contents"
    other_label = "English" if german else "Deutsch"
    index = f"{prefix}docs/signum-suite-{language}.html"
    if GUIDE.fullmatch(relative.name):
        counterpart = relative.with_name(relative.stem.rsplit("-", 1)[0] + f"-{other}.md")
    else:
        counterpart = Path("README_EN.md" if german else "README.md")
    if counterpart not in sources:
        counterpart = Path("docs") / f"signum-suite-{other}.md"
    alternate = (counterpart.name if counterpart.parent == relative.parent
                 else prefix + counterpart.as_posix()).removesuffix(".md") + ".html"
    return (f'<nav class="help-nav" aria-label="{label}">'
            f'<a href="{escape(index, quote=True)}">{label}</a>'
            f'<a href="{escape(alternate, quote=True)}" lang="{other}">{other_label}</a></nav>')


def mark_external_links(content, language):
    label = "extern" if language == "de" else "external"

    def mark(match):
        opening, body = match.groups()
        if re.search(r"\((?:extern|external)\)", body, re.IGNORECASE):
            return match.group(0)
        return f'{opening}{body} <span class="external-label">({label})</span></a>'

    return re.sub(r'(<a\b[^>]*href="(?:https?://|mailto:|//)[^"]+"[^>]*>)(.*?)</a>',
                  mark, content, flags=re.IGNORECASE | re.DOTALL)


def render_bundle(destination, root=ROOT):
    destination = Path(destination)
    root = Path(root)
    sources = sorted(p for p in (root / "docs").glob("signum-*.md") if GUIDE.fullmatch(p.name))
    sources += [root / name for name in ("README.md", "README_EN.md", "CHANGELOG.md")]
    relative_sources = {source.relative_to(root) for source in sources}
    for source in sources:
        relative = source.relative_to(root)
        target = (destination / relative).with_suffix(".html")
        target.parent.mkdir(parents=True, exist_ok=True)
        match = GUIDE.fullmatch(source.name)
        language = match.group(1) if match else ("en" if source.stem.endswith("_EN") else "de")
        prefix = "../" if relative.parent == Path("docs") else ""
        markdown_source = source.read_text(encoding="utf-8")
        if relative.name in ("README.md", "README_EN.md"):
            label = "Programmversion" if language == "de" else "Application version"
            markdown_source = re.sub(
                r"<!-- version-display -->.*?<!-- /version-display -->",
                lambda _: f"**{label}:** {APP_VERSION}",
                markdown_source, count=1, flags=re.DOTALL)
        # The Markdown index link is for GitHub; HTML has shared navigation.
        markdown_source = re.sub(
            r"(?m)^\[(?:Inhaltsverzeichnis|Contents)\]\(signum-suite-(?:de|en)\.md\)\n",
            "", markdown_source, count=1)
        content = markdown.markdown(markdown_source,
                                    extensions=["extra", "toc"],
                                    extension_configs={"toc": {"slugify": slugify_unicode}})
        content = re.sub(r'href="((?![a-zA-Z]+:|//)[^"#]+)\.md(#[^"]*)?"',
                         lambda m: 'href="' + m[1] + '.html' + (m[2] or '') + '"', content)
        content = mark_external_links(content, language)
        nav = navigation(relative, language, relative_sources)
        title = source.read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
        target.write_text(
            f'<!doctype html>\n<html lang="{escape(language)}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{escape(title)}</title><link rel="stylesheet" href="{prefix}docs/help.css">'
            f'</head><body><main>{nav}{content}</main></body></html>\n', encoding="utf-8")
    shutil.copy2(root / "docs/help.css", destination / "docs/help.css")
    shutil.copytree(root / "images/screenshots", destination / "images/screenshots", dirs_exist_ok=True)
    for name in ("logo.svg", "banner.svg", "screenshot.svg"):
        shutil.copy2(root / "images" / name, destination / "images" / name)
    shutil.copy2(root / "LICENSE", destination / "LICENSE")
