from __future__ import annotations

import re
from html import unescape
from html.parser import HTMLParser
from typing import Any


class TextOnlyParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.active = True
        self.buf: list[str] = []
        self.skiplist = {"script", "style"}

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag in self.skiplist:
            self.active = False

    def handle_endtag(self, tag: str) -> None:
        if tag in self.skiplist:
            self.active = True

    def handle_data(self, data: str) -> None:
        if self.active and data:
            self.buf.append(data)

    def get_text(self) -> str:
        messy = "".join(self.buf)
        return " ".join(messy.split())


def html2text(html: str, skip_pre: bool = False) -> str:
    parser = TextOnlyParser()
    if skip_pre:
        parser.skiplist.add("pre")

    parser.feed(html)
    return parser.get_text()


def _utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le", errors='surrogatepass')) // 2


def extract_signal_styles(markup: str) -> tuple[str, list[str]]:
    """Convert HTML syntax to Signal text styles.

    This implementation has limited functionality, and only supports the features
    we do use:
    * only supports <b> and <code> tags
    * does not support nested (<b><code>text</code></b>) tags
    * Supports emoji and multi-byte char
    
    Example:
    >>> extract_signal_styles("1<b>foo</b> bar")
    ('1foo bar', ['1:3:BOLD'])
    >>> extract_signal_styles("😀<b>hi</b>")
    ('😀hi', ['2:2:BOLD'])
    """
    text = ""
    styles: list[str] = []
    tag, tag_idx = "", 0
    utf16_pos = 0  # current position in UTF-16 code units

    for part in re.split(r"(</?(?:b|code)>)", markup):
        if part == "<b>":
            tag = "BOLD"
            tag_idx = utf16_pos
        elif part == "</b>":
            assert tag == "BOLD"
            len_tagged = utf16_pos - tag_idx
            styles.append(f"{tag_idx}:{len_tagged}:{tag}")
        elif part == "<code>":
            tag = "MONOSPACE"
            tag_idx = utf16_pos
        elif part == "</code>":
            assert tag == "MONOSPACE"
            len_tagged = utf16_pos - tag_idx
            styles.append(f"{tag_idx}:{len_tagged}:{tag}")
        else:
            part = unescape(part)
            text += part
            utf16_pos += _utf16_len(part)

    return text, styles
