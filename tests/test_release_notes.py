import pytest
from tools.release_notes import release_section, compose_notes


def test_exact_release_section():
    changelog = "# Changelog\n\n## [Unreleased]\n- Future\n## [3.0.0] – Release\n- Änderung\n### Detail\n- More\n## [2.5.0]\n- Old\n"
    assert release_section(changelog, "3.0.0") == "- Änderung\n### Detail\n- More"


@pytest.mark.parametrize("changelog", [
    "## [3.0.01]\n- Wrong",
    "## [3.0.0]\n\n## [2.5.0]\n- Old",
    "## [3.0.0]\n- One\n## [3.0.0]\n- Two",
])
def test_invalid_release_section(changelog):
    with pytest.raises(ValueError):
        release_section(changelog, "3.0.0")


def test_compose_notes():
    generated = "## What's Changed\n* PR #1\n\n## New Contributors\n* Alice\n\n**Full Changelog**: link"
    assert compose_notes("- Änderung", generated) == "## What's Changed\n\n- Änderung\n\n## Pull Requests\n* PR #1\n\n## New Contributors\n* Alice\n\n**Full Changelog**: link\n"


def test_generated_notes_without_heading():
    assert compose_notes("- Change", "**Full Changelog**: link") == "## What's Changed\n\n- Change\n\n## Pull Requests\n\n**Full Changelog**: link\n"
    with pytest.raises(ValueError):
        compose_notes("- Change", "")
