"""Secret and personal-data guard for Spider memory.  [local patch: playwright-ai-scaffold]

Spider's "never store" rules were enforced only by the LLM's instructions. Memory is committed
to git and shared with the team (and exported to other projects as kits), so the tools check too:

  spider.py add        refuses a strand that looks like it holds a secret or personal data
  spider.py check      reports any that are already in the web (error -> CI fails)
  kit export / import  leave such lines out and say how many
  catalogue (harvest)  drops a doc comment that looks like it holds one

Pattern-based, so best effort: it catches the shapes (keys, tokens, private keys, connection
strings, "password: value", e-mail addresses, card and phone numbers), not a secret written in
plain words. Mirrors src/learning/redact.ts and the reviewer's SECRET_SHAPE in the TypeScript side.
"""
import re

# value of a credential-like key: password: hunter2, api_key="abc123", token=xyz
_KEY = r"(?:pass(?:word|wd|phrase|code)?|pwd|secret|token|api[-_ ]?key|apikey|access[-_ ]?key|private[-_ ]?key|client[-_ ]?secret)"
_ENVISH = r"(?:\$\{?|<|process\.env|ENV:|env\.|os\.environ|vault|\[redacted\]|\*{3,}|from |in |via |stored |kept |(?-i:[A-Z][A-Z0-9_]{2,}(?![A-Za-z0-9])))"

PATTERNS = [
    ("aws access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("google api key", re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b")),
    ("stripe key", re.compile(r"\b(?:sk|rk|pk)_(?:live|test)_[0-9A-Za-z]{10,}\b")),
    ("npm token", re.compile(r"\bnpm_[0-9A-Za-z]{20,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}")),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("connection string secret", re.compile(r"\b(?:AccountKey|SharedAccessKey|Password|Pwd)=[^;'\"\s]+", re.I)),
    ("authorization header", re.compile(r"\b(?:Bearer|Basic)\s+[A-Za-z0-9._~+/=-]{12,}")),
    ("credential value", re.compile(r"\b\w*" + _KEY + r"\w*['\"]?\s*[:=]\s*(?!" + _ENVISH + r")['\"]?[^\s'\",;]{4,}", re.I)),
    ("url with credentials", re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@", re.I)),
    # long random-looking token: upper, lower and digits, no path separators (so file paths and
    # pure-hex hashes such as git shas don't match)
    ("long token", re.compile(r"(?<![\w/.-])(?=[A-Za-z0-9+_=-]*\d)(?=[A-Za-z0-9+_=-]*[a-z])(?=[A-Za-z0-9+_=-]*[A-Z])[A-Za-z0-9+_=-]{32,}(?![\w/.-])")),
    ("email address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("phone number", re.compile(r"(?<![\w.-])\+\d{1,3}[ -]?\d{2,4}[ -]?\d{3,4}[ -]?\d{3,4}\b")),
]


CARD_RE = re.compile(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)")


def _luhn(digits):
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total, alt = total + d, not alt
    return total % 10 == 0


def findings(text):
    """Names of the sensitive shapes found in text (never the values themselves)."""
    if not text:
        return []
    t = str(text)[:4000]
    found = {name for name, rx in PATTERNS if rx.search(t)}
    for m in CARD_RE.finditer(t):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and _luhn(digits):
            found.add("card number")
    return sorted(found)


def message(where, kinds):
    return (f"{where} looks like it contains {', '.join(kinds)}. Spider never stores secrets or personal "
            "data: store where it is kept instead (for example 'token in the CI secret API_TOKEN', "
            "'test users in the vault path X').")
