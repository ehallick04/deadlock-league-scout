"""Escape player-controlled text before Streamlit renders it as markdown."""
_MARKDOWN = "\\`*_{}[]()#+-.!|<>$~"


def _safe(text):
    if not text:
        return ""
    out = "".join("\\" + c if c in _MARKDOWN else c for c in str(text))
    return out.replace("\n", " ").replace("\r", " ")
