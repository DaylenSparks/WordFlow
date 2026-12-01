"""根据例句里目标词所在位置前后的词，判断它在该处的词性。"""

from __future__ import annotations

import re

from wordflow.dictionary import normalize_pos

_TOKEN = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
_DET = frozenset(
    "a an the this that these those my your his her its our their some any no every each another both".split()
)
_BE = frozenset("am is are was were be been being".split())
_LINK = frozenset(
    "feel feels felt seem seems seemed look looks looked become became get gets got stay stays stayed sound sounds sounded remain remains remained keep keeps kept".split()
)
_MODAL = frozenset("will would can could may might must shall should do does did".split())
_POS_ALIAS = {"interj": "int", "i": "int"}


def guess_pos_at(sentence: str, char_start: int, char_end: int) -> str | None:
    """按字符位置定位目标词并判断该处的词性，支持同句多次出现同一拼写。"""
    text = sentence or ""
    matches = list(_TOKEN.finditer(text))
    if not matches:
        return None
    index = None
    for i, match in enumerate(matches):
        if match.start() <= char_start < match.end() or (match.start() == char_start and match.end() == char_end):
            index = i
            break
    if index is None:
        return None
    return _guess_at_token_index(text, matches, index)


def guess_pos(sentence: str, forms: list[str]) -> str | None:
    text = sentence or ""
    matches = list(_TOKEN.finditer(text))
    if not matches:
        return None
    wanted = {form.strip().lower() for form in forms if form and form.strip()}
    if not wanted:
        return None
    index = next((i for i, m in enumerate(matches) if m.group(0).lower() in wanted), None)
    if index is None:
        return None
    return _guess_at_token_index(text, matches, index)


def _guess_at_token_index(sentence: str, matches: list[re.Match], index: int) -> str | None:
    tokens = [m.group(0) for m in matches]
    lowered = [token.lower() for token in tokens]
    previous = lowered[index - 1] if index else ""
    following = lowered[index + 1] if index + 1 < len(lowered) else ""
    if index == 0 and re.match(rf"^\s*{re.escape(tokens[0])}\s*,", sentence or "", re.IGNORECASE):
        return "interj"
    if previous in _DET or previous.endswith("'s"):
        return "n"
    if previous == "as":
        return "adv"
    if previous in _MODAL or previous == "to":
        return "v"
    if previous in _BE or previous in _LINK:
        return "adj"
    if _verbish(previous) and following not in _DET:
        return "adv"
    if following in {"enough", "known", "done"} or following.endswith("ly"):
        return "adv"
    return None


def pos_matches(left: str, right: str) -> bool:
    return _family(left) == _family(right) and _family(left) != ""


def _family(pos: str) -> str:
    normalized = normalize_pos(pos)
    return _POS_ALIAS.get(normalized, normalized)


def _verbish(token: str) -> bool:
    if not token or token in _DET:
        return False
    if token in _BE or token in _MODAL or token in _LINK:
        return True
    if len(token) > 4 and token.endswith("ing") and token not in {"thing", "nothing", "something", "everything"}:
        return True
    return len(token) > 3 and token.endswith("ed")
