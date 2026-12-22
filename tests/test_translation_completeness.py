from babel.messages.catalog import Catalog

from tools.translations import completeness_errors, check_catalogs


def test_complete_catalog():
    template = Catalog()
    template.add("Hello")
    catalog = Catalog(locale="en")
    catalog.add("Hello", "Hello")
    assert list(completeness_errors(template, catalog)) == []


def test_missing_obsolete_empty_and_fuzzy():
    template = Catalog()
    for msg in ("Missing", "Empty", "Fuzzy"):
        template.add(msg)
    catalog = Catalog(locale="en")
    catalog.add("Empty", "")
    catalog.add("Fuzzy", "Fuzzy", flags={"fuzzy"})
    catalog.add("Old", "Old")
    errors = list(completeness_errors(template, catalog))
    assert len(errors) == 4
    for prefix in ("Missing message", "Obsolete message",
                   "Incomplete translation", "Fuzzy translation"):
        assert any(error.startswith(prefix) for error in errors)


def test_incomplete_plural():
    template = Catalog()
    template.add(("File", "Files"))
    catalog = Catalog(locale="pl")
    catalog.add(("File", "Files"), ("Plik", "Pliki", ""))
    assert any(error.startswith("Incomplete translation")
               for error in completeness_errors(template, catalog))


def test_missing_catalogs(tmp_path):
    assert not check_catalogs(Catalog(), tmp_path)
