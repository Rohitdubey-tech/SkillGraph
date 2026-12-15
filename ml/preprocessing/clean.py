"""Text cleaning for job descriptions and resumes (pipeline steps 2-3)."""
from __future__ import annotations

import html
import re
import unicodedata

_TAG_BLOCK = re.compile(r"</?(p|div|br|li|ul|ol|h[1-6]|tr|section)[^>]*>", re.I)
_TAG = re.compile(r"<[^>]+>")
_SCRIPT = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.I | re.S)
_URL = re.compile(r"https?://\S+|www\.\S+")
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002700-\U000027BF\U0001F000-\U0001F02F]+")
_BULLET = re.compile(r"^\s*(?:[-*•▪◦●·]|\d+[.)])\s+", re.M)
_SPACES = re.compile(r"[ \t\u00a0]+")
_BLANKS = re.compile(r"\n\s*\n+")


def strip_html(text: str) -> str:
    text = _SCRIPT.sub(" ", text)
    text = _TAG_BLOCK.sub("\n", text)
    text = _TAG.sub(" ", text)
    return html.unescape(text)


def normalize(text: str) -> str:
    """Unicode-normalise, unify quotes/dashes, drop emoji, URLs and e-mails."""
    text = unicodedata.normalize("NFKC", text)
    text = (text.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"')
                .replace("\u201d", '"').replace("\u2013", "-").replace("\u2014", "-"))
    text = _EMOJI.sub(" ", text)
    text = _URL.sub(" ", text)
    text = _EMAIL.sub(" ", text)
    return text


def clean_text(raw: str | None) -> str:
    """Full cleaning: HTML removal, normalisation, bullet + whitespace tidy-up.

    Line breaks are preserved because section headers ("Requirements:") are
    used downstream to separate required from preferred skills.
    """
    if not raw:
        return ""
    text = strip_html(raw)
    text = normalize(text)
    text = _BULLET.sub("- ", text)
    text = _SPACES.sub(" ", text)
    text = "\n".join(line.strip() for line in text.splitlines())
    text = _BLANKS.sub("\n\n", text)
    return text.strip()


_SENT_SPLIT = re.compile(r"(?<=[.!?;])\s+(?=[A-Z0-9(])|\n+")


def split_sentences(text: str) -> list[str]:
    """Fast rule-based sentence/bullet splitter used for batch processing."""
    return [s.strip(" -") for s in _SENT_SPLIT.split(text) if s and s.strip(" -")]


_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9+#.\-/]*[A-Za-z0-9+#]|[A-Za-z]")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text)
