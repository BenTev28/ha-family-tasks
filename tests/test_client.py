"""CalDAV client hardening (no server needed)."""

from __future__ import annotations

import pytest

from custom_components.family_tasks.backends.caldav.client import CalDavClient, ForeignHref, _leaf


def _client(url: str) -> CalDavClient:
    return CalDavClient(None, url, "user", "pw")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "href",
    [
        "/remote.php/dav/calendars/user/family/",
        "https://cloud.example.com/remote.php/dav/calendars/user/family/x.ics",
        "https://cloud.example.com:443/dav/",
        "https://CLOUD.example.com./dav/",
        "https://p42-dav.example.com/1234/calendars/",  # sibling host (iCloud style)
    ],
)
def test_allowed_hrefs(href: str) -> None:
    client = _client("https://cloud.example.com/remote.php/dav")
    assert client._allowed(client.url_for(href))


@pytest.mark.parametrize(
    "href",
    [
        "http://cloud.example.com/dav/",  # downgrade to plain http
        "https://attacker.test/dav/",
        "//attacker.test/dav/",  # scheme relative
        "https://cloud.example.com:8443/dav/",
        "https://example.com.attacker.test/dav/",
        "https://evilexample.com/dav/",
        "https://user:pw@cloud.example.com/dav/",
        "https://192.168.1.1/dav/",
        "https://cloud.example.com:99999/dav/",
    ],
)
def test_foreign_hrefs_refused(href: str) -> None:
    client = _client("https://cloud.example.com/remote.php/dav")
    assert not client._allowed(client.url_for(href))


def test_ip_address_server_allows_only_itself() -> None:
    client = _client("https://192.168.1.10:5232")
    assert client._allowed(client.url_for("/user/family/"))
    assert not client._allowed("https://192.168.1.11:5232/user/family/")


def test_two_label_host_allows_its_subdomains_only() -> None:
    client = _client("https://example.com/dav")
    assert client._allowed("https://p1.example.com/dav/")
    assert not client._allowed("https://other.com/dav/")


async def test_foreign_href_is_never_requested() -> None:
    class Session:
        def request(self, *args, **kwargs):
            raise AssertionError("request must not be sent")

    client = CalDavClient(Session(), "https://cloud.example.com/dav", "user", "pw")  # type: ignore[arg-type]
    with pytest.raises(ForeignHref):
        await client.get("https://attacker.test/x.ics")


def test_not_found_names_only_the_last_segment() -> None:
    assert _leaf("https://cloud.example.com/dav/calendars/household/family/abc.ics") == "abc.ics"
    assert _leaf("https://cloud.example.com/dav/calendars/household/family/") == "family"
