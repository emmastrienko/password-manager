"""Rich-text comment sanitizing. The editor's HTML is never trusted: only a small
allowlist of tags survives, and links are restricted to http(s) and mailto."""

import re

import nh3

ALLOWED_TAGS = {
    "p",
    "br",
    "strong",
    "b",
    "em",
    "i",
    "u",
    "s",
    "code",
    "blockquote",
    "ul",
    "ol",
    "li",
    "a",
}
ALLOWED_ATTRIBUTES = {"a": {"href"}}
ALLOWED_URL_SCHEMES = {"http", "https", "mailto"}

_EMPTY_HTML = re.compile(r"^(\s|<p>\s*</p>|<br\s*/?>)*$")


def sanitize_comment(html: str | None) -> str | None:
    """Clean editor HTML; returns None for an empty comment."""
    if html is None:
        return None
    cleaned = nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes=ALLOWED_URL_SCHEMES,
        link_rel="noopener noreferrer nofollow",
        strip_comments=True,
    ).strip()
    return None if _EMPTY_HTML.match(cleaned) else cleaned
