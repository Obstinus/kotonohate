"""Readings of words with letters or numbers: what is read the foreign way stands in katakana.

ＰＳ５ ぴーえすふぁいぶ -> ピーエスファイブ, ４Ｋ よんけー -> よんケー, ＪＩＳ規格 じすきかく -> ジスきかく
"""

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).parent

# How the letters are called.
_NAMES = {
    "a": "えー|えい", "b": "びー", "c": "しー", "d": "でぃー|でー", "e": "いー", "f": "えふ", "g": "じー", "h": "えいち|えっち",
    "i": "あい", "j": "じぇー|じぇい", "k": "けー|けい", "l": "える", "m": "えむ", "n": "えぬ", "o": "おー", "p": "ぴー",
    "q": "きゅー", "r": "あーる", "s": "えす", "t": "てぃー|てー", "u": "ゆー", "v": "ぶい|ゔぃー", "w": "だぶりゅー|だぶる",
    "x": "えっくす", "y": "わい", "z": "ぜっと|ずぃー|ぜーた",
    "α": "あるふぁ", "β": "べーた", "γ": "がんま", "δ": "でるた", "ε": "いぷしろん|えぷしろん", "ζ": "ぜーた|つぇーた",
    "η": "いーた|えーた", "θ": "しーた|てーた", "ι": "いおた", "κ": "かっぱ", "λ": "らむだ", "μ": "みゅー", "ν": "にゅー",
    "ξ": "ぐざい|くさい|くしー", "ο": "おみくろん", "π": "ぱい", "ρ": "ろー", "σ": "しぐま", "τ": "たう",
    "υ": "うぷしろん|ゆぷしろん", "φ": "ふぁい|ふぃー", "χ": "かい", "ψ": "ぷさい|ぷしー", "ω": "おめが",
}
_SIGNS = {
    "&": "あんど|えん|あん", "+": "ぷらす", "-": "まいなす", "%": "ぱーせんと|ぱー", "#": "しゃーぷ|はっしゅたぐ|なんばー",
    "♯": "しゃーぷ", "№": "なんばー", "@": "あっとまーく|あっと", "/": "すらっしゅ|ぱー", ".": "どっと|ぽいんと", "=": "いこーる",
    "×": "ばい|くろす", "♡": "らぶ|はーと", "♥": "らぶ|はーと", "★": "すたー", "☆": "すたー", "∞": "いんふぃにてぃ", "$": "どる",
}
_UNITS = "じゅう|じゅっ|じっ|とお|ひゃく|びゃく|ぴゃく|ひゃっ|びゃっ|ぴゃっ|せん|ぜん|まん|おく"
_AFTER_UNIT = "|".join(f"(?<={unit})" for unit in (*_UNITS.split("|"), "はた", "はつ"))
_JAPANESE = {  # the digits, read in Japanese
    "0": f"ぜろ|れい|まる|{_AFTER_UNIT}", "1": f"いち|いっ|ひと|つい|い|(?={_UNITS})", "2": "に[いー]?|ふた|ふつ|はた|はつ",
    "3": "さん|みっ|み", "4": "よん|よっ|よ|し", "5": "ごー?|いつ|い", "6": "ろく|ろっ|むっ|むい|む", "7": "しち|なな|なの",
    "8": "はち|はっ|やっ|よう|や", "9": "きゅう|きゅー|ここの|く",
}
_ENGLISH = (  # numbers read in English, the longer ones first
    "だぶる|とりぷる|ぜろ|おー|わん|ふぁー|つー|とぅえるぶ|と[ぅう]ぇ?えんてぃー?|とぅー|せ(?=か)|すりー|さーてぃー?ん?|さー(?=ど)|"
    "ふぉーてぃー?ん?|ふぉー|ふぃふてぃー?ん?|ふぁいぶ|しっくすてぃー?ん?|しっくす|せぶんてぃー?ん?|せぶん|えいてぃー?ん?|えい[とつ]?|"
    "ないんてぃー?ん?|ないん|いれぶん|はんどれっど|さうざんど?|みりおん|ぽいんと|どっと"
)
_NOT_FIRST = "(?![ぁぃぅぇぉゃゅょゎっんー])"  # no stretch begins with these


def _plain(c):
    """A wide, small or raised letter, digit or sign as the ordinary one, in lower case."""
    plain = unicodedata.normalize("NFKC", c)
    return plain.lower() if len(plain) == 1 else c


def _kind(c):
    if "ァ" <= c <= "ヴ" or "ヷ" <= c <= "ヺ":
        return "katakana"
    if "ぁ" <= c <= "ゖ":
        return "hiragana"
    if _plain(c) in _JAPANESE:
        return "number"
    if c in "々〻〆ヵヶゝゞヽヾ〇ー" or "㐀" <= c <= "鿿" or "豈" <= c <= "﫿" or c >= "𠀀":
        return "kanji"
    return "letters" if c.isalnum() else "signs"


def _stretches(word, over_dots=False):
    """Split a word into stretches of one kind. Letters stay together over what stands between them: Q&A, GO!GO!."""
    runs = []
    for c in word:
        kind = runs[-1][0] if c == "ー" and runs and runs[-1][0] in ("katakana", "hiragana") else _kind(c)
        if runs and runs[-1][0] == kind:
            runs[-1][1] += c
        else:
            runs.append([kind, c])
    i = 1
    while i < len(runs) - 1:
        (before, a), (kind, signs), (after, b) = runs[i - 1:i + 2]
        if before == after and kind == "signs" and (
                before == "number" and signs in (".", ",", ":", "・")
                or before == "letters" and not set(signs) & set("（(") and (signs != "・" or over_dots)):
            runs[i - 1:i + 2] = [[before, a + signs + b]]
        else:
            i += 1
    return runs


def is_foreign(word):
    """Whether a word has letters, numbers or signs that may be read the foreign way."""
    return any(kind in ("letters", "number") for kind, _ in _stretches(word)) or bool(set(map(_plain, word)) & set("&+%#@№♯"))


@lru_cache(None)
def _kanji():
    with open(HERE.parent / "entries" / "kanji.jsonl", encoding="utf-8") as f:
        return {k["char"]: [*k["on"], *k["kun"]] for k in map(json.loads, f)}


@lru_cache(None)
def _kanji_readings(c):
    """A pattern for the ways to read a kanji inside a word: 本 ほん, ぼん, ぽん."""
    ways = {"ヶ": {"か", "が", "こ"}, "ヵ": {"か", "が"}, "〇": {"ぜろ", "れい", "まる"}, "々": {".+?"}}.get(c) or set()
    for reading in _kanji().get(c, ()):
        reading = _as_hiragana(reading)
        stem = reading.split("(")[0]
        ways |= {stem, re.sub("[()]", "", reading)}
    for way in list(ways):
        voiced = way[0].translate(str.maketrans("かきくけこさしすせそたちつてとはひふへほ", "がぎぐげござじずぜぞだじずでどばびぶべぼ"))
        ways |= {voiced + way[1:], way[0].translate(str.maketrans("はひふへほ", "ぱぴぷぺぽ")) + way[1:]}
    ways |= {way[:-1] + "っ" for way in ways if len(way) > 1 and way[-1] in "つくちき"}
    return "|".join(sorted(ways, key=len, reverse=True)) or ".+?"


def _english(text):
    """A pattern for a number read in English. Ten is left out elsewhere, because it is the point of a number in Japanese."""
    return f"(?:{_ENGLISH}{'|てん' if '10' in ''.join(map(_plain, text)) else ''})+"


def _pattern(runs, spelled, known):
    """The reading as a pattern with one group for each stretch.

    spelled: letters are called by their names (Ｔ, てぃー), or else they are read as a word (ＶＩＰ, びっぷ).
    known: kanji are read as the kanji entries say, or else in any way.
    """
    pattern = ""
    for kind, text in runs:
        if kind in ("katakana", "hiragana"):
            part = _as_hiragana(text)
        elif kind == "letters" and spelled:
            part = _NOT_FIRST + "".join(f"(?:{_NAMES.get(c) or _SIGNS.get(c, '') + '|'})" for c in map(_plain, text))
        elif kind == "number":
            japanese = "".join(f"(?:{_JAPANESE[c]})(?:{_UNITS})?" if c in _JAPANESE else "(?:てん)?" for c in map(_plain, text))
            part = f"{_NOT_FIRST}(?:{japanese}|{_english(text)})"
        elif kind == "kanji" and known:
            part = _NOT_FIRST + "".join(f"(?:{_kanji_readings(c)})" for c in text)
        elif kind == "signs":
            part = "|".join(["[^ぁ-ゖ]*?", *(_SIGNS[c] for c in map(_plain, text) if c in _SIGNS)])
        else:
            part = _NOT_FIRST + ".+?"
        pattern += f"({part})"
    return re.compile(pattern)


def _as_katakana(text):
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in text)


def _as_hiragana(text):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def reading_with_letters(word, reading):
    """The reading of a word with letters or numbers, or None if it can't be matched up with the word."""
    kinds = [kind for kind, _ in _stretches(word) if kind != "signs"]
    # Between letters read as a word and kanji of an unknown reading, nothing tells where one ends.
    beside = any({a, b} == {"letters", "kanji"} for a, b in zip(kinds, kinds[1:]))
    for spelled, known in ((True, True), (True, False), (False, True), *([] if beside else [(False, False)])):
        runs = _stretches(word, over_dots=not spelled)
        match = _pattern(runs, spelled, known).fullmatch(reading)
        if match:
            break
    else:
        return None
    result = ""
    for i, ((kind, text), part) in enumerate(zip(runs, match.groups())):
        around = {kind for kind, _ in (runs[i - 1:i] + runs[i + 1:i + 2])}
        if kind == "katakana":
            result += text
        elif kind == "signs" and not part and set(text) <= set("・＝=") and 0 < i < len(runs) - 1 and not around & {"kanji", "number"}:
            result += text  # the dot of a name stays
        elif kind in ("letters", "signs") or kind == "number" and re.fullmatch(_english(text), part):
            result += _as_katakana(part)
        elif kind == "number":
            result += part.replace("ぜろ", "ゼロ")
        else:
            result += part
    return result
