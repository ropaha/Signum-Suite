"""Offline help generation, assets, fallback and browser integration."""
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote

from PIL import Image
import pytest

from tb2 import help_viewer, build_identity, settings
from tb2.help_render import render_bundle


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for attr in ("href", "src"):
            if attr in attrs:
                self.links.append(attrs[attr])


def parse(path):
    parser = Links()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


@pytest.fixture
def bundle(tmp_path):
    destination = tmp_path / "offline help"
    render_bundle(destination)
    return destination


def test_bundle(bundle):
    for topic in help_viewer.TOPICS:
        for language in ("de", "en"):
            page = help_viewer.resolve_help(bundle, topic, language)
            parser = parse(page)
            assert "../docs/help.css" in parser.links
            if topic == "settings":
                assert all("settings-" + section in parser.ids
                           for section in help_viewer.SETTINGS_SECTIONS)
            for link in parser.links:
                url = urlsplit(link)
                if url.scheme or url.netloc:
                    continue
                target = (page.parent / unquote(url.path)).resolve() if url.path else page
                assert target.is_file(), (page, link)
                if url.fragment:
                    assert unquote(url.fragment) in parse(target).ids, (page, link)
    images = list((bundle / "images/screenshots").glob("*.png"))
    assert len(images) >= 16
    for image in images:
        with Image.open(image) as png:
            assert png.format == "PNG"
            png.verify()


def test_fallback(bundle):
    assert help_viewer.resolve_help(bundle, "textfinder", "de-DE").name.endswith("-de.html")
    assert help_viewer.resolve_help(bundle, "textfinder", "pl").name.endswith("-en.html")
    english = help_viewer.resolve_help(bundle, "textfinder", "en")
    english.unlink()
    assert help_viewer.resolve_help(bundle, "textfinder", "pl").name.endswith("-de.html")
    polish = english.with_name("signum-textfinder-pl.html")
    polish.write_text("test", encoding="utf-8")
    assert help_viewer.resolve_help(bundle, "textfinder", "pl").name == polish.name


def test_browser(bundle, monkeypatch):
    opened = []
    monkeypatch.setattr(help_viewer, "prepare_help", lambda: bundle)
    monkeypatch.setattr(help_viewer, "get_language", lambda: "pl")
    monkeypatch.setattr(help_viewer.webbrowser, "open", lambda url: opened.append(url) or True)
    assert help_viewer.open_help(None, "settings", "resources") == "break"
    redirect = bundle / "docs/signum-settings-en-resources-jump.html"
    assert opened == [redirect.as_uri()]
    assert (bundle / "docs/signum-settings-en.html").as_uri() + "#settings-resources" in redirect.read_text(encoding="utf-8")


def test_frozen_help(bundle, tmp_path, monkeypatch):
    import shutil
    extracted = tmp_path / "extracted"
    shutil.copytree(bundle, extracted / "help")
    persistent = tmp_path / "browser"
    monkeypatch.setattr(help_viewer.sys, "frozen", True, raising=False)
    monkeypatch.setattr(help_viewer.sys, "_MEIPASS", str(extracted), raising=False)
    monkeypatch.setattr(help_viewer, "help_directory", lambda: persistent)
    assert help_viewer.prepare_help() == persistent
    # Simulate the vanished PyInstaller extraction directory without relying
    # on Windows allowing immediate deletion of copied screenshot assets.
    missing = tmp_path / "missing-extraction"
    assert not missing.exists()
    monkeypatch.setattr(help_viewer.sys, "_MEIPASS", str(missing))
    assert help_viewer.prepare_help() == persistent
    assert help_viewer.resolve_help(persistent, "analyzer", "en").is_file()


def test_hidden_version_is_opt_in(tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    monkeypatch.setattr(settings, "settings_path", lambda: path)
    monkeypatch.setattr(build_identity, "identity", lambda: ("dev", "12345678"))
    assert build_identity.window_title("Signum Analyzer", "2.5.0-dev") == "Signum Analyzer – 2.5.0-dev [dev]"
    assert not path.exists()
    settings.save_option("hide_version", True)
    settings.save_option("language", "en")
    assert settings.load_settings()["hide_version"] is True
    assert build_identity.window_title("Signum Analyzer", "2.5.0-dev") == "Signum Analyzer"
    assert "dev" in build_identity.info_identity()
    path.write_text('{"language": "en"}', encoding="utf-8")
    assert "2.5.0-dev" in build_identity.window_title("Signum Analyzer", "2.5.0-dev")
    assert "hide_version" not in settings.load_settings()


def test_source_help_refresh(tmp_path, monkeypatch):
    import shutil
    from tb2.help_render import ROOT
    source = tmp_path / "source"
    source.mkdir()
    for folder in ("docs", "images"):
        shutil.copytree(ROOT / folder, source / folder)
    for name in ("README.md", "README_EN.md", "CHANGELOG.md", "LICENSE"):
        shutil.copy2(ROOT / name, source / name)
    destination = tmp_path / "browser"
    monkeypatch.setattr(help_viewer, "ROOT", source)
    monkeypatch.setattr(help_viewer, "help_directory", lambda: destination)
    monkeypatch.setattr(help_viewer.sys, "frozen", False, raising=False)
    help_viewer.prepare_help()
    page = help_viewer.resolve_help(destination, "textfinder", "en")
    assert "Live refresh marker" not in page.read_text(encoding="utf-8")
    guide = source / "docs/signum-textfinder-en.md"
    guide.write_text(guide.read_text(encoding="utf-8") + "\n\nLive refresh marker\n", encoding="utf-8")
    help_viewer.prepare_help()
    assert "Live refresh marker" in page.read_text(encoding="utf-8")


def test_source_catalogs(tmp_path, monkeypatch):
    from tb2 import i18n
    source = tmp_path / "en/LC_MESSAGES/messages.po"
    source.parent.mkdir(parents=True)
    source.write_text('msgid "Hilfe"\nmsgstr "Help"\n', encoding="utf-8")
    monkeypatch.setattr(i18n, "LOCALE_DIR", tmp_path)
    monkeypatch.setattr(i18n.sys, "frozen", False, raising=False)
    i18n.compile_source_catalogs()
    assert "en" in i18n.available_languages()
    import gettext
    assert gettext.translation("messages", tmp_path, languages=["en"]).gettext("Hilfe") == "Help"


def test_changelog_browser(bundle, monkeypatch):
    opened = []
    monkeypatch.setattr(help_viewer, "prepare_help", lambda: bundle)
    monkeypatch.setattr(help_viewer, "get_language", lambda: "en")
    monkeypatch.setattr(help_viewer.webbrowser, "open", lambda url: opened.append(url) or True)
    page = bundle / "CHANGELOG.html"
    assert page.is_file()
    assert "docs/help.css" in parse(page).links
    assert help_viewer.open_help(None, "changelog") == "break"
    assert opened == [page.as_uri()]


def test_format_documentation(bundle):
    from tb2.document_parser import FORMATS
    for language in ("de", "en"):
        page = help_viewer.resolve_help(bundle, "formats", language)
        content = page.read_text(encoding="utf-8")
        for signature in FORMATS.values():
            assert signature in content
        for topic in ("textfinder", "textcounter", "analyzer", "settings"):
            guide = help_viewer.resolve_help(bundle, topic, language)
            assert f"signum-formats-{language}.html" in parse(guide).links
    assert help_viewer.resolve_help(bundle, "formats", "pl").name == "signum-formats-en.html"


def test_help_cache_identity(tmp_path, monkeypatch):
    monkeypatch.setattr(help_viewer, "settings_path", lambda: tmp_path / "settings.json")
    monkeypatch.setattr(help_viewer.sys, "frozen", True, raising=False)
    extracted = tmp_path / "extracted"
    source = extracted / "help"
    source.mkdir(parents=True)
    (source / "page.html").write_text("first", encoding="utf-8")
    monkeypatch.setattr(help_viewer.sys, "_MEIPASS", str(extracted), raising=False)
    try:
        help_viewer.help_directory.cache_clear()
        first = help_viewer.prepare_help()
        help_viewer.help_directory.cache_clear()
        assert help_viewer.prepare_help() == first
        (source / "page.html").write_text("second", encoding="utf-8")
        help_viewer.help_directory.cache_clear()
        second = help_viewer.prepare_help()
        assert second != first
        assert (first / "page.html").read_text(encoding="utf-8") == "first"
        assert (second / "page.html").read_text(encoding="utf-8") == "second"
    finally:
        help_viewer.help_directory.cache_clear()


def test_suite_index(bundle):
    for language in ("de", "en"):
        page = help_viewer.resolve_help(bundle, "suite", language)
        links = parse(page).links
        for topic in ("textfinder", "textcounter", "analyzer", "settings", "resources", "formats"):
            assert f"signum-{topic}-{language}.html" in links
        assert "../CHANGELOG.html" in links
        assert ("../README.html" if language == "de" else "../README_EN.html") in links
        assert "https://github.com/ropaha/Signum-Suite" in links
        assert f"signum-suite-{'en' if language == 'de' else 'de'}.html" in links


def test_shared_navigation(bundle):
    for topic in help_viewer.TOPICS:
        for language, other in (("de", "en"), ("en", "de")):
            page = help_viewer.resolve_help(bundle, topic, language)
            content = page.read_text(encoding="utf-8")
            assert '<nav class="help-nav"' in content
            assert f'href="../docs/signum-suite-{language}.html"' in content
            assert f'href="signum-{topic}-{other}.html"' in content
            assert 'target="_blank"' not in content
    for name, language, alternate in (("README.html", "de", "README_EN.html"),
                                       ("README_EN.html", "en", "README.html")):
        links = parse(bundle / name).links
        assert f"docs/signum-suite-{language}.html" in links
        assert alternate in links
    links = parse(bundle / "CHANGELOG.html").links
    assert "docs/signum-suite-de.html" in links
    assert "docs/signum-suite-en.html" in links


def test_external_link_labels():
    from tb2.help_render import mark_external_links
    content = '<a href="https://example.org">Link</a> <a href="local.html">Local</a>'
    assert '(extern)' in mark_external_links(content, "de")
    assert '(external)' in mark_external_links(content, "en")
    assert '<a href="local.html">Local</a>' in mark_external_links(content, "en")
    already = '<a href="https://example.org">Link (extern)</a>'
    assert mark_external_links(already, "de") == already


def test_readme_versions_offline(bundle):
    from tb2.version import APP_VERSION
    for name, label in (("README.html", "Programmversion"),
                        ("README_EN.html", "Application version")):
        page = bundle / name
        assert f"<strong>{label}:</strong> {APP_VERSION}" in page.read_text(encoding="utf-8")
        assert not any("img.shields.io" in link for link in parse(page).links)
