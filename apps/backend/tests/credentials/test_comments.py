import pytest

from src.credentials.comments import sanitize_comment


@pytest.mark.parametrize(
    ("html", "expected"),
    [
        ("<p>PIN: <strong>4821</strong></p>", "<p>PIN: <strong>4821</strong></p>"),
        ("<ul><li>код 1</li><li>код 2</li></ul>", "<ul><li>код 1</li><li>код 2</li></ul>"),
        ("<p><script>alert(1)</script>ok</p>", "<p>ok</p>"),
        ('<p onclick="steal()">x</p>', "<p>x</p>"),
        ('<img src=x onerror="steal()">', ""),
        ('<a href="javascript:steal()">x</a>', '<a rel="noopener noreferrer nofollow">x</a>'),
        (
            '<a href="https://example.com" target="_blank">x</a>',
            '<a href="https://example.com" rel="noopener noreferrer nofollow">x</a>',
        ),
        ("<!-- hidden --><p>x</p>", "<p>x</p>"),
    ],
    ids=["format", "list", "script", "event-handler", "img", "js-link", "link", "html-comment"],
)
def test_keeps_formatting_and_strips_anything_executable(html: str, expected: str) -> None:
    assert (sanitize_comment(html) or "") == expected


@pytest.mark.parametrize("html", [None, "", "   ", "<p></p>", "<p> </p><br>", "<script>x</script>"])
def test_empty_comments_become_none(html: str | None) -> None:
    assert sanitize_comment(html) is None
