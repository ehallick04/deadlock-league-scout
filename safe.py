"""Escape player-controlled text before Streamlit renders it as markdown.

Personanames and team names are chosen by players. Streamlit renders markdown in
captions, expander labels and metric help, so a name of `[click](http://...)`
would otherwise render as a link someone else chose.
"""
_MARKDOWN = "\\`*_{}[]()#+-.!|<>$~"


def _safe(text):
    if not text:
        return ""
    out = "".join("\\" + c if c in _MARKDOWN else c for c in str(text))
    return out.replace("\n", " ").replace("\r", " ")
