"""Build the Yomitan dictionaries from the entry files.

    python3 export/yomitan.py OUT_FOLDER REVISION

REVISION is a date such as 2026.12.22. For each dictionary this writes the plain
files to OUT_FOLDER/<name>/, the importable archive to OUT_FOLDER/<name>.zip and
a copy of its index to OUT_FOLDER/<name>-index.json. Yomitan reads that copy from
the latest release to see whether there is a newer version.
Only the Python standard library is needed.
"""
import json
import re
import shutil
import sys
import zipfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote

from classical import older_texts
from common import (
    KANJI_LABELS, KIND_LABELS, LANGUAGES, LICENSE, NAME, PARTIAL_LANGUAGES, REPOSITORY, VARIETY_LABELS, as_hiragana,
    as_katakana, comes_last, conjugations, furigana_parts, headwords, kana_of, label_names, load_entries, plain_furigana,
    reading_key, translated, with_extras,
)
from inflect import inflect, inflects

ROWS_PER_FILE = 10_000
# The Portuguese translation is published by a fork, so its updates and reports go there.
HOMES = {"pt": "https://github.com/Obstinus/kotonohate"}
CREDITS = {"pt": f"{LICENSE}. Tradução para o português: {HOMES['pt']}"}

TITLE = {
    ("terms", "en"): f"{NAME} Words (English)",
    ("terms", "ja"): f"{NAME} ことば",
    ("kanji", "en"): f"{NAME} Kanji (English)",
    ("kanji", "ja"): f"{NAME} 漢字",
    ("terms", "pt"): f"{NAME} Palavras (Português)",
    ("kanji", "pt"): f"{NAME} Kanji (Português)",
}
DESCRIPTION = {
    ("terms", "en"): "One short explanation in English for each Japanese word, name and saying.",
    ("terms", "ja"): "ことば一つに短い説明を一つ。日本語で読む人のための辞書。",
    ("kanji", "en"): "One short explanation in English for each kanji.",
    ("kanji", "ja"): "漢字一字に短い説明を一つ。",
    ("terms", "pt"): "Uma explicação curta em português para cada palavra, nome e ditado japonês. Tradução em andamento.",
    ("kanji", "pt"): "Uma explicação curta em português para cada kanji. Tradução em andamento.",
}
# Shown below the description in Yomitan's list of dictionaries.
HELP = {
    "en": "For a newer version, press “Check for Updates” in the list of dictionaries.\n"
          f"Found a mistake? Tell us at {REPOSITORY}/issues",
    "ja": "新しい版は、辞書一覧の「Check for Updates」から入手できます。\n"
          f"誤りにお気づきの際は、こちらでお知らせください。{REPOSITORY}/issues",
    "pt": "Para uma versão mais nova, clique em “Check for Updates” na lista de dicionários.\n"
          f"Achou um erro? Avise em {HOMES['pt']}/issues",
}

# Yomitan's category for each label, which sets its colour.
KIND_CATEGORIES = {
    "culture": "expression", "place": "name", "work": "name", "person": "name", "name": "name", "idiom": "expression",
}

# What Yomitan shows between an older text and the word it leads to.
OLDER_NAMES = {
    "en": ("old spelling", "classical form"), "ja": ("旧仮名遣い", "文語の形"), "pt": ("grafia antiga", "forma clássica"),
}
OLDER_NOTE = {
    "en": "Old spelling of {} ({})", "ja": "{}（{}）の旧仮名遣い", "pt": "Grafia antiga de {} ({})",
}
OLDER_SCORE = -700  # below every entry
# Kana that is how a name or a rare word is read, but far more often a piece of an ordinary sentence. Yomitan takes
# the longest text it finds, so いいだろう would open 飯田 (いいだ), and になった the word 担う (になう). A noun also comes
# before a verb's form of the same sound: した opens 下 before する. One text to a line:
# - after tabs the word that is meant and, if it needs one, a note to be shown; it comes first, the others follow
# - or only the kana, for a reading that is not looked for. をした is no form of 食す (をす), したの has no 田野 (たの).
#   A word is then still found by exactly that kana, a name only the way it is written.
_LINES = [line.split("\t") for line in Path(__file__).with_name("in_sentences.txt").read_text(encoding="utf-8").splitlines()]
IN_SENTENCES = [(text, word, note) for text, word, *note in (line for line in _LINES if len(line) > 1)]
NOT_LOOKED_FOR = {text for text, *meant in _LINES if not meant}
NAMES = {"name", "person", "work"}
UNSEEN = "\u200b"  # takes no room; a reading with it looks the same and is not found
VARIETY_CATEGORIES = {"classical": "archaism"}  # the others keep Yomitan's plain colour

# Yomitan shows a kanji in three columns: explanation, readings, and facts (level, strokes and, in
# the last row, the look-alikes). It makes the last two so narrow that they break after any
# character, and leaves no space between a fact and its label. Here they stay whole where the
# pop-up has room for them, measured in letters. The readings are never narrower than their
# heading, which some readers hide. A word of the explanation that is too long for its line
# breaks, or it would push the facts out of the pop-up.
KANJI_STYLES = """\
.kanji-glyph-data {
    container-type: inline-size;
}
.kanji-gloss-content {
    overflow-wrap: anywhere;
}
.kanji-readings {
    min-width: 4.6em;
}
.kanji-info-table th {
    white-space: nowrap;
}
.kanji-info-table td {
    padding-left: 0.75em;
}
@container (min-width: 24em) {
    .kanji-info-table td {
        word-break: keep-all;
    }
    .kanji-info-table tr:last-child td {
        white-space: nowrap;
    }
}
@container (min-width: 27em) {
    .kanji-reading {
        white-space: nowrap;
    }
}
"""


def conjugation_rule(pos, word, reading):
    """Yomitan's code for how a row inflects, so that conjugated forms are found.

    Yomitan trusts the code: with a wrong one できた doesn't lead to できる, and with one on a
    word that doesn't inflect, other words are taken for its forms.
    """
    if not inflects(word, pos) and not inflects(reading, pos):
        return ""
    if pos.startswith("godan"):
        return "v5"
    if pos == "suru" and (reading or word).endswith("ずる"):
        return "vz"  # 信じて comes from 信ずる
    return {"ichidan": "v1", "i-adjective": "adj-i", "suru": "vs", "kuru": "vk"}[pos]


def with_ruby(text):
    """Turn {漢字|かんじ} into ruby elements."""
    parts = [
        part if isinstance(part, str)
        else {"tag": "ruby", "content": [part[0], {"tag": "rt", "content": part[1]}]}
        for part in furigana_parts(text)
    ]
    return parts[0] if len(parts) == 1 else parts


def as_searched(text):
    """The texts under which Yomitan looks a text up: as it is, and all in hiragana or in katakana."""
    return {text, as_hiragana(text), as_katakana(text)}


def search_keys(entry):
    """The rows of an entry as (word, reading) -> pos: every spelling with its reading the way Yomitan's dictionaries write it.

    Yomitan finds a row by its word or its reading. A reading that keeps the katakana of its
    word (ゴミぶくろ) is no longer found by a text in hiragana alone, so where no other row
    answers to it, the plain reading gets a row of its own.
    """
    spellings = list(zip(headwords(entry), conjugations(entry)))
    keys = {}
    for (word, reading), pos in spellings:
        keys.setdefault((word, reading_key(word, reading)), pos)
    found = {text for pair in keys for text in pair}
    for (word, reading), pos in spellings:
        if reading and not as_searched(reading) & found:
            # In katakana if the word is: アイスクリーム・ソーダ is also looked up as アイスクリームソーダ.
            plain = kana_of(word) if kana_of(word) == as_katakana(reading) else reading
            keys[plain, ""] = pos
            found.add(plain)
    return keys


def last_keys(keys, written, read, forms):
    """The rows of an entry that comes last, changed so that Yomitan does put it there.

    Yomitan ranks a row whose word is the searched text above all rows whose reading is,
    and both above rows that it only finds by changing the text to the other kana, whatever
    their scores. written, read and forms are the texts of the other entries, see texts_of. So a
    word in kana takes its place under the same word if there is one (ある). Where the text is
    only the reading of others, it is found by its reading, too: まける as マケル, まける, below
    負ける. And where the others are only written in katakana, so is this one: まっと under マット.
    A text that is also a form of another word gives way to it in the same manner: いじれる is
    first of all いじる. An ending keeps its sign and is found by its reading: 〜き, き.
    """
    changed = {}
    endings = {kana_of(word) for word, _ in keys if "〜" in word}
    for (word, reading), pos in keys.items():
        kana = kana_of(word)
        if not kana and as_hiragana(reading) != reading and (as_hiragana(reading), "") in keys:
            reading = as_hiragana(reading)  # 入ル as いる, not いル, so that it needs no row for いる alone
        elif kana and not reading:
            hiragana, katakana = as_hiragana(kana), as_katakana(kana)
            here = hiragana in written or hiragana in read
            there = katakana in written or katakana in read or hiragana in forms
            if any(key != kana and not kana_of(other) and as_hiragana(key) == kana for other, key in keys):
                continue
            if "〜" in word:
                reading = katakana if there and not here else kana
            elif kana in endings:
                continue
            elif word != kana:
                pass  # なした？ is only that with its sign
            elif there and kana == katakana and conjugation_rule(pos, katakana, "") in written.get(katakana, ()):
                pass
            elif conjugation_rule(pos, hiragana, "") in written.get(hiragana, ()):
                word = hiragana
            elif here:
                word, reading = katakana, hiragana
            elif there:
                word = katakana
        changed.setdefault((word, reading), pos)
    return changed


def texts_of(terms, keys):
    """How the entries that don't come last are written, as text -> their codes, how they are read, and their forms.

    Of the forms only those that an entry that comes last is written like.
    """
    written, read, forms = defaultdict(set), set(), set()
    last = {as_hiragana(kana_of(word) or "") for entry, entry_keys in zip(terms, keys) if comes_last(entry) for word, _ in entry_keys}
    for entry, entry_keys in zip(terms, keys):
        if not comes_last(entry):
            for (word, reading), pos in entry_keys.items():
                written[word].add(conjugation_rule(pos, word, reading) if not reading else None)
                read.add(reading)
                if pos:
                    core, more, _ = inflect(reading or word, pos)
                    forms |= last.intersection(core + more)
    return written, read, forms


def only_seen(keys):
    """The rows of an entry, with a reading only to be seen, not found, where sentences are full of that kana."""
    return {(word, reading[0] + UNSEEN + reading[1:] if reading in NOT_LOOKED_FOR else reading): pos
            for (word, reading), pos in keys.items()}


def related_links(words, known):
    content = []
    for word in words:
        if content:
            content.append("　")
        if as_searched(word) & known:
            query = re.sub("[%&+#]", lambda sign: quote(sign[0]), word)
            content.append({"tag": "a", "href": f"?query={query}&wildcards=off", "content": word})
        else:
            content.append(word)
    return content


def term_content(entry, lang, known):
    blocks = []
    if "facts" in entry:
        blocks.append({
            "tag": "div", "data": {"part": "facts"}, "lang": lang,
            "style": {"fontSize": "0.85em"}, "content": with_ruby(entry["facts"][lang]),
        })
    blocks.append({
        "tag": "div", "data": {"part": "text"}, "lang": lang,
        "content": with_ruby(entry["text"][lang]),
    })
    links = related_links(entry.get("related", []), known)
    if links:
        blocks.append({
            "tag": "div", "data": {"part": "related"}, "lang": "ja",
            "style": {"fontSize": "0.85em", "marginTop": "0.25em"}, "content": links,
        })
    return {"type": "structured-content", "content": blocks}


def older_rows(older, rows, lang):
    """Rows for old spellings (思ふ, をとこ) and classical forms (受くる), which lead to the word as it is written today.

    Such a row opens every entry with that word. Where the word is read in several ways (男 is おとこ,
    おのこ, だん), an old spelling gets a row with the text of the entry it belongs to instead, below the
    word of today. Its reading is an old one, too, or a search for おとこ would show the entry twice.
    Yomitan sorts by the number of names between a text and its word, so a classical form has two
    and comes after the forms that Yomitan undoes itself.
    """
    spelling, form = OLDER_NAMES[lang]
    old, forms = older
    readings, first = {}, {}
    for row in rows:
        readings.setdefault(row[0], set()).add(row[1])
        first.setdefault(row[6], row)
    found = {}
    for text, number, word, reading, pos, kana in old:
        if len(readings.get(word, ())) == 1:
            rule = conjugation_rule(pos, text, "")
            found.setdefault((text, word), [text, "", "", rule, OLDER_SCORE, [[word, [spelling]]], 0, ""])
        else:
            _, _, tag, _, _, [content], _, _ = first[number + 1]
            link = {"tag": "a", "href": f"?query={word}&wildcards=off", "content": word}
            before, after = OLDER_NOTE[lang].format("|", reading).replace("()", "").replace("（）", "").strip().split("|")
            note = {"tag": "div", "data": {"part": "today"}, "lang": lang, "style": {"fontSize": "0.85em"},
                    "content": [part for part in (before, link, after) if part]}
            content = [{**content, "content": [note, *content["content"]]}]
            row = [text, kana, tag, conjugation_rule(pos, text, ""), OLDER_SCORE, content, number + 1, ""]
            found.setdefault((text, number), row)
    for text, _, word, _, pos, _ in forms:
        # Yomitan knows 高き.
        if word in readings and not (pos == "i-adjective" and text.endswith("き")):
            found.setdefault((text, word), [text, "", "", "", OLDER_SCORE, [[word, [form, text]]], 0, ""])
    return list(found.values())


def older_in(older, terms, lang):
    """The older texts whose entry has a text in this language, numbered among those entries."""
    numbers = {}
    for number, entry in enumerate(terms):
        if lang in entry["text"]:
            numbers[number] = len(numbers)
    return [[found._replace(number=numbers[found.number]) for found in texts if found.number in numbers] for texts in older]


def pieces(terms, rows):
    """Rows that lead from a text in a sentence to the word that is meant.

    Yomitan puts the shortest way to a word first. The one without a step beats a name read like the text,
    the one with a step is there for its note.
    """
    ways = [(text, [[word, []], *([word, [shown]] for shown in note)]) for text, word, note in IN_SENTENCES]
    ways += [(reading.replace(UNSEEN, ""), [[word, []]]) for word, reading, _, _, _, _, number, _ in rows
             if UNSEEN in reading and terms[number - 1]["kind"] not in NAMES]
    there = {text for row in rows for text in row[:2]}  # a translation may still lack the word
    return [[text, "", "", "", OLDER_SCORE, way, 0, ""] for text, way in ways if way[0][0] in there]


def term_rows(terms, older, lang):
    keys = [search_keys(entry) for entry in terms]
    others = texts_of(terms, keys)
    keys = [last_keys(k, *others) if comes_last(entry) else k for entry, k in zip(terms, keys)]
    keys = [only_seen(k) for k in keys]
    # Every text that a search finds: spellings and readings.
    known = {text for entry_keys in keys for pair in entry_keys for text in pair if text}
    rows = []
    for number, (entry, entry_keys) in enumerate(zip(terms, keys), 1):
        content = [term_content(entry, lang, known)]
        tag = " ".join(label_names(entry, lang))
        common = entry.get("common", 0)
        for i, ((word, reading), pos) in enumerate(entry_keys.items()):
            # Common words sort first; the leading spelling wins over the others, and
            # a word seldom written this way comes after all that usually are.
            score = common - (1 if i else 0) - (200 if word in entry.get("seldom", ()) else 0)
            rows.append([word, reading, tag, conjugation_rule(pos, word, reading), score, content, number, ""])
    return rows + older_rows(older, rows, lang) + pieces(terms, rows)


def kanji_rows(kanji, lang):
    rows = []
    for entry in kanji:
        stats = {
            "level": entry.get("level"),
            "strokes": str(entry.get("strokes") or ""),
            "similar": "、".join(entry.get("similar") or []),
        }
        rows.append([
            entry["char"], " ".join(entry["on"]), " ".join(entry["kun"]), "",
            [plain_furigana(entry["text"][lang])],
            {name: value for name, value in stats.items() if value},
        ])
    return rows


def write_dictionary(out, content, lang, revision, rows, tags, styles=""):
    name = f"{content}-{lang}"
    home = HOMES.get(lang, REPOSITORY)
    latest_release = f"{home}/releases/latest/download"
    files = {"index.json": {
        "title": TITLE[content, lang], "revision": revision, "format": 3, "sequenced": True,
        "author": NAME, "description": f"{DESCRIPTION[content, lang]}\n\n{HELP[lang]}",
        "attribution": CREDITS.get(lang, LICENSE),
        "sourceLanguage": "ja", "targetLanguage": lang, "url": home,
        "isUpdatable": True, "indexUrl": f"{latest_release}/{name}-index.json",
        "downloadUrl": f"{latest_release}/{name}.zip",
    }}
    stem = "term_bank" if content == "terms" else "kanji_bank"
    for start in range(0, len(rows), ROWS_PER_FILE):
        files[f"{stem}_{start // ROWS_PER_FILE + 1}.json"] = rows[start:start + ROWS_PER_FILE]
    files["tag_bank_1.json"] = tags
    if styles:
        files["styles.css"] = styles

    folder = out / name
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    archive = out / f"{name}.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for file_name, data in files.items():
            path = folder / file_name
            text = data if file_name.endswith(".css") else json.dumps(data, ensure_ascii=False, separators=(",", ":"))
            path.write_text(text, encoding="utf-8")
            z.write(path, file_name)
    shutil.copyfile(folder / "index.json", out / f"{name}-index.json")
    print(f"{archive}: {len(rows):,} rows, {archive.stat().st_size / 1e6:.1f} MB")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    out, revision = Path(sys.argv[1]), sys.argv[2]
    terms, kanji = load_entries()
    older = older_texts(terms)
    for lang in LANGUAGES + PARTIAL_LANGUAGES:
        kind_tags = [
            [name, KIND_CATEGORIES[kind], 0, tooltip, 0] for kind, (name, tooltip) in KIND_LABELS[lang].items()
        ]
        stat_tags = [[key, "misc", i, label, 0] for i, (key, label) in enumerate(KANJI_LABELS[lang].items())]
        variety_tags = [
            [name, VARIETY_CATEGORIES.get(variety, ""), 1, tooltip, 0]
            for variety, (name, tooltip) in VARIETY_LABELS[lang].items()
        ]
        rows = term_rows(with_extras(terms, lang), older_in(older, terms, lang), lang)
        write_dictionary(out, "terms", lang, revision, rows, kind_tags + variety_tags)
        write_dictionary(out, "kanji", lang, revision, kanji_rows(translated(kanji, lang), lang), stat_tags, KANJI_STYLES)


if __name__ == "__main__":
    main()
