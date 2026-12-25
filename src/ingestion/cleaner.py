import re
import unicodedata

# Zero-width space, word joiner, BOM and soft hyphen
INVISIBLE_CHARS = re.compile("[\u200b\u2060\ufeff\u00ad]")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
TRAILING_SPACES = re.compile(r"[ \t]+$", re.MULTILINE)
EXTRA_BLANK_LINES = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    """Tidy text without changing its wording or Markdown structure."""
    text = unicodedata.normalize("NFC", text)
    text = INVISIBLE_CHARS.sub("", text)
    text = text.replace("\u00a0", " ")  # non-breaking space
    text = HTML_COMMENT.sub("", text)
    text = TRAILING_SPACES.sub("", text)
    text = EXTRA_BLANK_LINES.sub("\n\n", text)
    return text.strip()
