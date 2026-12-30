"""What every exporter shares: reading the entry files, readings over kanji, labels."""
import json
import re
import sys
from pathlib import Path

from letters import is_foreign, reading_with_letters

ENTRIES = Path(__file__).resolve().parent.parent / "entries"
NAME = "言ノ果テ"
NAME_LATIN = "kotonohate"
REPOSITORY = "https://github.com/friedrich-de/kotonohate"
# What someone who shares a dictionary has to pass on. Written into the files that have a place for it.
LICENSE = f"{NAME} ({NAME_LATIN}), CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/), {REPOSITORY}"
LANGUAGES = ("en", "ja")
# Translations that don't cover every entry yet. Only Yomitan gets them, with the entries that are done.
PARTIAL_LANGUAGES = ("pt",)
# Entries that only one language has.
EXTRAS = {"pt": ENTRIES.parent / "translation" / "pt" / "extras.jsonl"}
TITLES = {
    ("words", "en"): f"{NAME} Words (English)",
    ("words", "ja"): f"{NAME} ことば",
    ("kanji", "en"): f"{NAME} Kanji (English)",
    ("kanji", "ja"): f"{NAME} 漢字",
}

# Label shown beside an entry: kind -> (name, tooltip). Plain words get none.
KIND_LABELS = {
    "en": {
        "culture": ("culture", "Culture, customs, history"),
        "place": ("place", "Place"),
        "work": ("work", "Book, film or other work"),
        "person": ("person", "Person"),
        "name": ("name", "Family name or first name"),
        "idiom": ("saying", "Idiom, saying or set phrase"),
    },
    "ja": {
        "culture": ("文化", "文化・風習・歴史"),
        "place": ("地名", "地名"),
        "work": ("作品", "本や映画などの作品"),
        "person": ("人物", "人名"),
        "name": ("名前", "名字や名前"),
        "idiom": ("成句", "慣用句・ことわざ・決まり文句"),
    },
    "pt": {
        "culture": ("cultura", "Cultura, costumes, história"),
        "place": ("lugar", "Lugar"),
        "work": ("obra", "Livro, filme ou outra obra"),
        "person": ("pessoa", "Pessoa"),
        "name": ("nome", "Sobrenome ou nome próprio"),
        "idiom": ("expressão", "Expressão, ditado ou frase feita"),
    },
}
# Second label, for words that are not today's standard Japanese: variety -> (name, tooltip).
# Yomitan separates labels by spaces, so a name has none.
VARIETY_LABELS = {
    "en": {
        "classical": ("classical", "Classical Japanese (bungo)"),
        "okinawan": ("Okinawan", "Okinawan"),
        "hokkaido": ("Hokkaido", "Dialect of Hokkaido"),
        "tohoku": ("Tohoku", "Dialect of Tohoku, the north of Honshu"),
        "kanto": ("Kanto", "Dialect of Kanto, the area around Tokyo"),
        "chubu": ("Chubu", "Dialect of Chubu, the middle of Honshu"),
        "kansai": ("Kansai", "Dialect of Kansai, the area around Osaka and Kyoto"),
        "chugoku": ("Chugoku", "Dialect of Chugoku, the west of Honshu"),
        "shikoku": ("Shikoku", "Dialect of Shikoku"),
        "kyushu": ("Kyushu", "Dialect of Kyushu"),
    },
    "ja": {
        "classical": ("古語", "古語・文語"),
        "okinawan": ("沖縄", "沖縄のことば"),
        "hokkaido": ("北海道", "北海道の方言"),
        "tohoku": ("東北", "東北地方の方言"),
        "kanto": ("関東", "関東地方の方言"),
        "chubu": ("中部", "中部地方の方言"),
        "kansai": ("関西", "関西地方の方言"),
        "chugoku": ("中国地方", "中国地方の方言"),
        "shikoku": ("四国", "四国地方の方言"),
        "kyushu": ("九州", "九州地方の方言"),
    },
    "pt": {
        "classical": ("clássico", "Japonês clássico (bungo)"),
        "okinawan": ("Okinawa", "Língua de Okinawa"),
        "hokkaido": ("Hokkaido", "Dialeto de Hokkaido"),
        "tohoku": ("Tohoku", "Dialeto de Tohoku, o norte de Honshu"),
        "kanto": ("Kanto", "Dialeto de Kanto, a região de Tóquio"),
        "chubu": ("Chubu", "Dialeto de Chubu, o centro de Honshu"),
        "kansai": ("Kansai", "Dialeto de Kansai, a região de Osaka e Quioto"),
        "chugoku": ("Chugoku", "Dialeto de Chugoku, o oeste de Honshu"),
        "shikoku": ("Shikoku", "Dialeto de Shikoku"),
        "kyushu": ("Kyushu", "Dialeto de Kyushu"),
    },
}
KANJI_LABELS = {
    "en": {"level": "Level", "strokes": "Strokes", "similar": "Similar"},
    "ja": {"level": "級", "strokes": "画数", "similar": "似た字"},
    "pt": {"level": "Nível", "strokes": "Traços", "similar": "Parecidos"},
}

FURIGANA = re.compile(r"\{([^|{}]+)\|([^{}]+)\}")
MARKS = "〜！!？?…。、"
SEPARATORS = "・＝="  # between the parts of a name


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def load_entries():
    terms = [e for path in ENTRIES.glob("terms/*.jsonl") for e in read_jsonl(path)]
    kanji = read_jsonl(ENTRIES / "kanji.jsonl")
    return sorted(terms, key=lambda e: e["id"]), sorted(kanji, key=lambda e: e["id"])


def translated(entries, lang):
    """The entries that have a text in this language."""
    return [entry for entry in entries if lang in entry["text"]]


def with_extras(terms, lang):
    """The entries that have a text in this language, then those that only this language has.

    A line of an extras file is an entry whose text and facts are in that language alone, or a
    spelling with the id of the entry to show for it: {"word": "笑いだす", "reading": "わらいだす", "same": "笑い出す|わらいだす"}.
    """
    entries = translated(terms, lang)
    if lang not in EXTRAS:
        return entries
    by_id = {entry["id"]: entry for entry in entries}
    extras = []
    for extra in read_jsonl(EXTRAS[lang]):
        entry = {"id": f"{extra['word']}|{extra.get('reading', '')}|{lang}", "common": 0, **extra}
        if "same" in extra:
            same = by_id.get(extra["same"])
            if not same:
                continue  # not translated yet
            entry.update({key: same[key] for key in ("kind", "text", "facts", "pos", "related") if key in same})
        else:
            entry.update({key: {lang: extra[key]} for key in ("text", "facts") if key in extra})
        extras.append(entry)
    return entries + extras


def without_marks(text):
    return "".join(c for c in text if c not in MARKS)


def reading_of(word, reading):
    """A spelling without the 〜 or ! of the leading form gets its reading without them too."""
    for mark in MARKS:
        if mark not in word:
            reading = reading.replace(mark, "")
    return "" if reading == word else reading


def label_names(entry, lang):
    """The labels to show beside an entry: its kind, then where or when the word is used."""
    names = [KIND_LABELS[lang][entry["kind"]][0]] if entry["kind"] in KIND_LABELS[lang] else []
    return names + [VARIETY_LABELS[lang][variety][0] for variety in entry.get("variety", [])]


def comes_last(entry):
    """Whether an entry stands after all others for the same text: an old or local word that is written or read like one of today."""
    return entry.get("common", 0) < 0


def headwords(entry):
    """Every way to write the entry, the leading one first, as (word, reading or "")."""
    reading = entry.get("reading", "")
    # A word in kana has no reading of its own, yet it is the reading of its spellings in kanji: 事 under こと.
    itself = "" if reading else as_hiragana(kana_of(entry["word"]) or "")
    pairs = [(w, reading or (itself if kana_of(w) is None else "")) for w in [entry["word"], *entry.get("spellings", [])]]
    pairs += [(f["word"], f["reading"]) for f in entry.get("forms", [])]
    return [(word, reading_of(word, kana)) for word, kana in pairs]


def conjugations(entry):
    """How each of the headwords() inflects: the entry's `pos`, unless a form has one of its own."""
    pos = entry.get("pos")
    same_reading = 1 + len(entry.get("spellings", []))
    return [pos] * same_reading + [form.get("pos", pos) or None for form in entry.get("forms", [])]


def as_hiragana(text):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def as_katakana(text):
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in text)


# Readings that reading_key() would get wrong, one in a line: the word, a tab, its reading.
_WRITTEN_OUT = {(word, as_hiragana(reading)): reading for word, reading in (
    line.split("\t") for line in Path(__file__).with_name("readings.txt").read_text(encoding="utf-8").splitlines())}
# Sounds that a reading in kanji only has where the word comes from abroad: 炒飯, ちゃーはん.
_FOREIGN_SOUND = re.compile("ー|ゔ|[てで]ぃ|ふ[ぁぃぇぉ]|う[ぃぇぉ]|[しじち]ぇ|[とど]ぅ|つぁ")


def _runs(word):
    """Split a word into stretches of one kind: katakana, hiragana, signs, and other (kanji, letters, digits)."""
    runs = []
    for c in word:
        if c == "ー" and runs and runs[-1][0] in ("katakana", "hiragana"):
            kind = runs[-1][0]
        elif "ァ" <= c <= "ヴ" or "ヷ" <= c <= "ヺ":  # ヵ and ヶ are read like kanji: 三ヶ月
            kind = "katakana"
        elif "ぁ" <= c <= "ゖ":
            kind = "hiragana"
        elif c.isalnum() or c in "々〆ヵヶ":
            kind = "other"
        else:
            kind = "signs"
        if runs and runs[-1][0] == kind:
            runs[-1][1] += c
        else:
            runs.append([kind, c])
    return runs


def _aligned(runs, reading):
    """The part of the reading that belongs to each stretch, or None if they don't fit together."""
    unread = "[^ぁ-ゖ]*?"  # not read, or in the reading as they are
    for other in (".+?", unread):  # kanji may have no part in the reading at all: 好ハオ, はお
        kinds = {"signs": unread, "other": other}
        match = re.fullmatch("".join(f"({kinds.get(kind) or re.escape(as_hiragana(text))})" for kind, text in runs), reading)
        if match:
            return match.groups()
    return None


def parts_of_reading(word, reading):
    """The part of a reading in hiragana that belongs to each stretch of kanji or kana, as (text, part), or None if they don't fit."""
    runs = _runs(word)
    parts = _aligned(runs, reading)
    return parts and [(text, part) for (_, text), part in zip(runs, parts)]


def reading_key(word, reading):
    """The reading as dictionaries for Yomitan write it: the word's katakana stays, and letters are read in katakana.

    ゴミ袋 ごみぶくろ -> ゴミぶくろ, Ｔシャツ てぃーしゃつ -> ティーシャツ, 炒飯 ちゃーはん -> チャーハン,
    アルバイト あるばいと -> "" (same as the word).

    Yomitan joins an entry with those of other dictionaries, and with pitch accents and
    frequencies, only where word and reading are exactly the same, so ours must be written
    the way theirs are. Where word and reading can't be matched up, the reading stays as it is.
    """
    if not reading or reading == word:
        return ""
    if (word, reading) in _WRITTEN_OUT:
        return _WRITTEN_OUT[word, reading]
    runs = _runs(word)
    kinds = {kind for kind, _ in runs}
    key = reading_with_letters(word, reading) if is_foreign(word) else None
    parts = None if is_foreign(word) else _aligned(runs, reading)
    if key is not None:
        pass
    elif kinds == {"other"} and _FOREIGN_SOUND.search(reading) and not is_foreign(word):
        key = as_katakana(reading)
    elif parts is not None:
        key = ""
        for i, ((kind, text), part) in enumerate(zip(runs, parts)):
            beside = {kind for kind, _ in runs[max(i - 1, 0):i] + runs[i + 1:i + 2]}
            if kind == "katakana":
                key += text
            elif kind == "signs" and not part and 0 < i < len(runs) - 1 and set(text) <= set(SEPARATORS) and "other" not in beside:
                key += text  # the dot of a name stays as well: サン・マリノきょうわこく
            else:
                key += part
    elif "katakana" in kinds and kinds <= {"katakana", "signs"}:
        # A katakana word whose reading spells a sound another way: ルームメイト, るーむめーと.
        key = as_katakana(reading)
    else:
        # No fit, as when a spelling leaves out part of what is read. Keep the katakana that is found, in order.
        key, done, skipped = "", 0, 0
        for kind, text in runs:
            if kind in ("katakana", "hiragana"):
                at = reading.find(as_hiragana(text), done + skipped)
                if at >= 0:
                    key += reading[done:at] + (text if kind == "katakana" else reading[at:at + len(text)])
                    done, skipped = at + len(text), 0
            elif kind != "signs":
                skipped = 1  # kanji and letters take up at least one sound
        key += reading[done:]
    # A word in kana needs no reading, with or without its signs: ラブライブ！, ダライ・ラマ.
    return "" if key in (word, kana_of(word)) else key


def kana_of(word):
    """A word without its signs if it is all kana, else nothing: アイスクリーム・ソーダ -> アイスクリームソーダ."""
    runs = _runs(word)
    if any(kind not in ("katakana", "hiragana", "signs") for kind, _ in runs):
        return None
    return "".join(text for kind, text in runs if kind != "signs")


def furigana_parts(text):
    """Split at {漢字|かんじ}: plain strings, and (kanji, reading) pairs."""
    parts = []
    end = 0
    for match in FURIGANA.finditer(text):
        if match.start() > end:
            parts.append(text[end:match.start()])
        parts.append((match[1], match[2]))
        end = match.end()
    if end < len(text):
        parts.append(text[end:])
    return parts


def plain_furigana(text):
    """For apps that can't put a reading over a word: 漢字 (かんじ)."""
    return FURIGANA.sub(r"\1 (\2)", text)


def date_of(revision):
    """2026.12.23.3 -> 2026.12.23"""
    return ".".join(revision.split(".")[:3])


def run(export, usage):
    """Start an exporter from the command line: OUT_FOLDER REVISION."""
    if len(sys.argv) != 3 or not re.fullmatch(r"\d{4}\.\d{1,2}\.\d{1,2}(\.\d+)?", sys.argv[2]):
        sys.exit(usage)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    export(out, sys.argv[2])
