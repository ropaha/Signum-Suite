from unittest.mock import MagicMock
from urllib.parse import parse_qs, urlsplit

import pytest

from tb2 import error_reporting, signum_info


@pytest.mark.parametrize("value, kind, expected", [
    (" 11.48 ", 1, "11.48"),
    ("11.48", 2, ""),
    (123, 1, ""),
    ("", 1, ""),
])
def test_signum_version(monkeypatch, value, kind, expected):
    registry = MagicMock()
    registry.REG_SZ = 1
    registry.QueryValueEx.return_value = (value, kind)
    monkeypatch.setattr(signum_info, "winreg", registry)
    assert signum_info.signum_version() == expected
    registry.OpenKey.assert_called_once_with(
        registry.HKEY_CURRENT_USER, r"Software\ZSS\Versions\SignumNext"
    )
    registry.QueryValueEx.assert_called_once_with(
        registry.OpenKey.return_value.__enter__.return_value, "Version"
    )


@pytest.mark.parametrize("error", [FileNotFoundError, PermissionError, OSError])
def test_registry_unavailable(monkeypatch, error):
    registry = MagicMock()
    registry.OpenKey.side_effect = error
    monkeypatch.setattr(signum_info, "winreg", registry)
    assert signum_info.signum_version() == ""


def test_no_winreg(monkeypatch):
    monkeypatch.setattr(signum_info, "winreg", None)
    assert signum_info.signum_version() == ""


@pytest.mark.parametrize("version", ["11.48", ""])
def test_email_url(monkeypatch, version):
    monkeypatch.setattr(error_reporting, "APP_VERSION", "2.3.2-dev")
    monkeypatch.setattr(error_reporting, "info_identity", lambda: "Branch: dev | Commit: abc123")
    monkeypatch.setattr(error_reporting.platform, "version", lambda: "10.0.26300")
    monkeypatch.setattr(error_reporting, "signum_version", lambda: version)
    monkeypatch.setattr(error_reporting, "_", lambda text: text)
    url = urlsplit(error_reporting.email_url("Signum Textfinder"))
    assert url.scheme == "mailto"
    assert url.path == "textfinder@hagen.me"
    fields = parse_qs(url.query)
    assert fields["subject"] == ["Signum Textfinder 2.3.2-dev – Bug report"]
    body = fields["body"][0]
    assert "Branch: dev | Commit: abc123" in body
    assert error_reporting.python_identity() in body
    assert "Windows: 10.0.26300" in body
    assert f"Signum: {version}\r\n" in body
    assert "%0D%0A" in url.query
    assert "\n" not in body.replace("\r\n", "")
    assert "\r" not in body.replace("\r\n", "")
    assert "Tatsächliches Ergebnis:" in body
    assert "TB2-/TBL- und LST-Datei" in body


@pytest.mark.parametrize("version", ["2.5.0", "2.4.1-dev", "2.4.1-beta.123.1"])
def test_issue_url(monkeypatch, version):
    monkeypatch.setattr(error_reporting, "APP_VERSION", version)
    url = urlsplit(error_reporting.issue_url())
    assert url.netloc == "github.com"
    assert url.path == "/ropaha/TB2-Textfinder/issues/new"
    assert parse_qs(url.query) == {"template": ["bug_report.yml"], "version": [version]}
