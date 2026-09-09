"""Presentation formatting helpers for public content."""

import html
import re
from markupsafe import Markup


_BR_RE = re.compile(r"&lt;br\s*/?&gt;|<br\s*/?>", re.IGNORECASE)
_URL_RE = re.compile(r"(https?://[^\s<]+)")
_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


def render_markdown_content(value, *, strip_title=None):
    """Render trusted admin-authored Markdown-ish content as article HTML.

    The portfolio stores some older posts with literal <br> separators, so
    normalize those first before parsing headings and paragraphs.
    """
    text = _normalize_content(value)
    if strip_title:
        text = _strip_duplicate_title(text, strip_title)
    if not text:
        return Markup("")

    blocks = []
    paragraph = []
    list_items = []
    list_type = None
    code_lines = []
    in_code = False

    def flush_paragraph():
        if paragraph:
            joined = " ".join(line.strip() for line in paragraph if line.strip())
            if joined:
                blocks.append(f"<p>{_render_inline(joined)}</p>")
            paragraph.clear()

    def flush_list():
        nonlocal list_type
        if list_items:
            items = "".join(f"<li>{_render_inline(item)}</li>" for item in list_items)
            tag = list_type or "ul"
            blocks.append(f"<{tag}>{items}</{tag}>")
            list_items.clear()
            list_type = None

    def flush_code():
        if code_lines:
            code = html.escape("\n".join(code_lines))
            blocks.append(f"<pre><code>{code}</code></pre>")
            code_lines.clear()

    for raw_line in text.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()

        if stripped.startswith("```"):
            if in_code:
                flush_code()
                in_code = False
            else:
                flush_paragraph()
                flush_list()
                in_code = True
            continue

        if in_code:
            code_lines.append(line)
            continue

        if not stripped:
            flush_paragraph()
            flush_list()
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if heading_match:
            flush_paragraph()
            flush_list()
            level = len(heading_match.group(1))
            blocks.append(f"<h{level}>{_render_inline(heading_match.group(2))}</h{level}>")
            continue

        unordered_match = re.match(r"^[-*]\s+(.+)$", stripped)
        ordered_match = re.match(r"^\d+[.)]\s+(.+)$", stripped)
        list_match = unordered_match or ordered_match
        if list_match:
            flush_paragraph()
            current_type = "ul" if unordered_match else "ol"
            if list_type and list_type != current_type:
                flush_list()
            list_type = current_type
            list_items.append(list_match.group(1))
            continue

        paragraph.append(stripped)

    flush_code()
    flush_paragraph()
    flush_list()

    return Markup("\n".join(blocks))


def _normalize_content(value):
    text = str(value or "")
    text = _BR_RE.sub("\n", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text.strip()


def _strip_duplicate_title(text, title):
    lines = text.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)

    if lines and lines[0].strip().lower() == f"# {title}".lower():
        lines.pop(0)

    return "\n".join(lines).strip()


def _render_inline(value):
    escaped = html.escape(value)
    link_tokens = []

    def store_link(match):
        token = f"@@LINK{len(link_tokens)}@@"
        link_tokens.append(
            f'<a href="{match.group(2)}" target="_blank" rel="noopener noreferrer">{match.group(1)}</a>'
        )
        return token

    escaped = _LINK_RE.sub(store_link, escaped)
    escaped = _URL_RE.sub(
        r'<a href="\1" target="_blank" rel="noopener noreferrer">\1</a>',
        escaped,
    )
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    for index, anchor in enumerate(link_tokens):
        escaped = escaped.replace(f"@@LINK{index}@@", anchor)
    return escaped
