from emails.sanitize import sanitize_email_html


def test_sanitize_removes_scripts_and_handlers():
    cleaned = sanitize_email_html(
        "<p>Hi</p><script>alert(1)</script>"
        "<img src=x onerror=\"alert(1)\">"
        "<a href=\"javascript:alert(1)\">link</a>"
    )

    assert "<script" not in cleaned
    assert "onerror" not in cleaned
    assert "javascript:" not in cleaned
    assert "<p>Hi</p>" in cleaned


def test_sanitize_keeps_safe_markup():
    cleaned = sanitize_email_html(
        "<h1>Title</h1><p><strong>Bold</strong> and <em>italic</em></p>"
        "<a href=\"https://example.com\">link</a>"
        "<img src=\"https://example.com/a.png\" alt=\"a\">"
    )

    assert "<h1>Title</h1>" in cleaned
    assert "<strong>Bold</strong>" in cleaned
    assert "<em>italic</em>" in cleaned
    assert 'href="https://example.com"' in cleaned
    assert 'alt="a"' in cleaned


def test_sanitize_empty():
    assert sanitize_email_html("") == ""
