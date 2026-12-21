"""Render the offline help bundle from repository sources (development/build only)."""
from html import escape
from pathlib import Path
import re
import shutil

import markdown
from markdown.extensions.toc import slugify_unicode

ROOT = Path(__file__).resolve().parent.parent
GUIDE = re.compile(r"signum-(?:textfinder|textcounter|analyzer|settings|formats|suite|resources)-([a-z]{2,3}(?:-[a-zA-Z]{2})?)\.md")


def render_bundle(destination, root=ROOT):
    destination = Path(destination)
    root = Path(root)
    sources = sorted(p for p in (root / "docs").glob("signum-*.md") if GUIDE.fullmatch(p.name))
    sources += [root / name for name in ("README.md", "README_EN.md", "CHANGELOG.md")]
    for source in sources:
        relative = source.relative_to(root)
        target = (destination / relative).with_suffix(".html")
        target.parent.mkdir(parents=True, exist_ok=True)
        match = GUIDE.fullmatch(source.name)
        language = match.group(1) if match else ("en" if source.stem.endswith("_EN") else "de")
        prefix = "../" if relative.parent == Path("docs") else ""
        content = markdown.markdown(source.read_text(encoding="utf-8"),
                                    extensions=["extra", "toc"],
                                    extension_configs={"toc": {"slugify": slugify_unicode}})
        content = re.sub(r'href="((?![a-zA-Z]+:|//)[^"#]+)\.md(#[^"]*)?"',
                         lambda m: 'href="' + m[1] + '.html' + (m[2] or '') + '"', content)
        title = source.read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
        target.write_text(
            f'<!doctype html>\n<html lang="{escape(language)}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{escape(title)}</title><link rel="stylesheet" href="{prefix}docs/help.css">'
            f'</head><body><main>{content}</main></body></html>\n', encoding="utf-8")
    shutil.copy2(root / "docs/help.css", destination / "docs/help.css")
    shutil.copytree(root / "images/screenshots", destination / "images/screenshots", dirs_exist_ok=True)
    for name in ("logo.svg", "banner.svg", "screenshot.svg"):
        shutil.copy2(root / "images" / name, destination / "images" / name)
    shutil.copy2(root / "LICENSE", destination / "LICENSE")
