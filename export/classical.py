"""What older texts have where today's Japanese is written or inflected in another way.

Old spellings: 思ふ, をとこ and きつと, written until 1946 for 思う, 男 and きっと. Classical forms: 受くる,
思は and 高かり, which no app traces back to 受ける, 思う and 高い. older_texts() lists both.

A text that is a word today, or that turns up inside today's Japanese, is left out, so that a
modern text is looked up as before.
"""
import re
from collections import Counter
from pathlib import Path
from typing import NamedTuple

from common import as_hiragana, conjugations, headwords, parts_of_reading

LARGE = str.maketrans("ぁぃぅぇぉっゃゅょゎ", "あいうえおつやゆよわ")
TODAY = str.maketrans("はひふへゐゑをぢづ", "わいうえいえおじず")
HIRAGANA = re.compile("[ぁ-ゖー]+")
KATAKANA = re.compile("[ァ-ヺ]")
KANJI = re.compile("[一-鿿㐀-䶿々𠀀-𲎯]")
# Titles and names of today, and words with these, are too young to have been written with a large つ or や.
YOUNG = {"work", "person", "name", "place"}
YOUNG_SIGNS = re.compile("[ァ-ヺＡ-Ｚａ-ｚ０-９A-Za-z0-9ぁぃぅぇぉ!?！？、。…]")

# Verbs that end in る today and had another ending: the sound before る, then the old ending.
# 受ける was 受く, 起きる was 起く, 答へる was 答ふ, 見える was 見ゆ and 植ゑる was 植う.
SHIMO_NIDAN = dict(zip("けげせぜてでねへべめれえゑ", "くぐすずつづぬふぶむるゆう"))
KAMI_NIDAN = dict(zip("きぎちぢじひびみりい", "くぐつづずふぶむるゆ"))
NIDAN = {**SHIMO_NIDAN, **KAMI_NIDAN}
# What a classical ending is joined to, for each sound a verb ends in: 書かむ, 書けど, 笑ひて, 立つる.
STEMS = {
    "く": "か", "ぐ": "が", "す": "さ", "つ": "た", "ぬ": ("な", "ん", "ぬる", "ぬれ"), "ぶ": "ばん", "む": "まん", "る": "ら", "ふ": "はひへうつ",
}
ADJECTIVE = ("う", "から", "かり", "かる", "かれ", "けれ")
# What follows 見, 着, 似 and the like. No app undoes 見し, since it takes 見 alone for no form of a verb.
AFTER_KANJI = (
    "し", "しか", "き", "けり", "ける", "けれ", "つ", "つる", "つれ", "ぬ", "ぬる", "ぬれ", "む", "め", "たり", "たる", "たれ", "けむ",
    "にけり", "てけり", "にし", "てし", "なむ", "てむ", "ばや", "まし", "よ",
)
WITH_PARTICLE = re.compile("(..+|[^ぁ-ゖ])(?:から|[はがをにでともかのへや])")
# Texts that would take over in ordinary sentences: はふら(ンス語), どこ(かへ)行った. Found in 59 million
# characters of dialogue, talks and example sentences; "かへる 変える" leaves out that word only. And texts
# that are no old ones: slang of today, and forms that look like another word (にぎやかさ).
LEFT_OUT = frozenset(Path(__file__).with_name("not_old.txt").read_text(encoding="utf-8").split("\n"))
LONGEST = 7  # kana and kanji of a word whose old forms are listed
COMMON = 15  # from here on, a noun with a particle after it is more likely than an old form: 会は


class Old(NamedTuple):
    """A text of old and what it leads to: the entry with this number, under this spelling."""
    text: str
    number: int
    word: str
    reading: str
    pos: str
    kana: str = ""  # how a text with kanji was read: 臭ひ, にほひ


def _written(entry):
    """Every (word, reading, pos, old kana) of an entry."""
    kana = [entry.get("old_kana", ())] * (1 + len(entry.get("spellings", ())))
    kana += [form.get("old_kana", ()) for form in entry.get("forms", ())]
    for (word, reading), pos, old in zip(headwords(entry), conjugations(entry), kana):
        yield word, reading, pos or "", old


def _in_old_kana(word, reading, old):
    """The kana of a word as in its old reading: 言い出す, いいだす, いひだす -> 言ひ出す"""
    if len(reading) != len(old):
        return word
    result, place = "", 0
    for text, part in parts_of_reading(word, reading) or [(word, "")]:
        result += old[place:place + len(part)] if text == part else text
        place += len(part)
    return result


def _old_ways(word, reading, pos, old_kana, kind):
    """The old ways to write a word, as (its reading, the word)."""
    kana = as_hiragana(reading or word)
    ways = [(old, _in_old_kana(word, kana, old) if reading else old) for old in old_kana]
    if pos == "godan-u" and not any(old.endswith("ふ") for old in old_kana):  # all of them had ふ
        ways.append((kana[:-1] + "ふ", word[:-1] + "ふ"))
    if kind not in YOUNG and not YOUNG_SIGNS.search(word):
        ways += [(old.translate(LARGE), text.translate(LARGE)) for old, text in ways]
        if not reading or word != word.translate(LARGE):  # きつと, 引つ張る
            ways.append((kana if reading else word.translate(LARGE), word.translate(LARGE)))
    return [way for way in dict.fromkeys(ways) if way != (kana, word)]


def _known_words(terms):
    """Every way to write or read an entry, with how common that word is."""
    words = {}
    for entry in terms:
        common = entry.get("common", 0)
        for word, reading in headwords(entry):
            for text in (word, as_hiragana(word), reading):
                if common > words.get(text, -1000):
                    words[text] = common
    return words


def _in_modern_text(terms, wanted):
    """How often each of these texts occurs in our explanations, which are written in the Japanese of today."""
    # Quotations may be old themselves, and 発言は is no 言は.
    other = re.compile("「[^「」]*」|『[^『』]*』|[一-鿿々]{2,}(?=[ぁ-ゖ])")
    text = "。".join(other.sub("。", entry["text"]["ja"]) for entry in terms if "classical" not in entry.get("variety", ()))
    return Counter(piece for length in (2, 3, 4)
                   for piece in filter(wanted.__contains__, map("".join, zip(*(text[start:] for start in range(length))))))


def _old_spellings(terms, words):
    found = {}
    for number, entry in enumerate(terms):
        for word, reading, pos, old_kana in _written(entry):
            if "〜" in word:
                continue
            for old, text in _old_ways(word, reading, pos, old_kana, entry["kind"]):
                for key in (text, old):
                    if len(key) > 1 and key not in words:
                        found.setdefault((key, number), Old(key, number, word, reading, pos, old if key != old else ""))
    return list(found.values())


def _endings(text, pos):
    """The classical forms of a word in its old spelling, as (how much to cut off, what to add)."""
    last, sound = text[-1], text[-2:-1]
    if pos == "ichidan" and last == "る":
        if sound == "ゐ":
            return 1, ["", "よ"]
        if sound in NIDAN and len(text) > 2:
            old = NIDAN[sound]
            return 2, [old, old + "る", old + "れ", sound + "よ"] + ([sound] if sound in "へゑひ" else [])
        if KANJI.fullmatch(sound):
            return 1, AFTER_KANJI
    elif pos in ("shimo-nidan", "kami-nidan"):
        sounds = {old: sound for sound, old in (SHIMO_NIDAN if pos == "shimo-nidan" else KAMI_NIDAN).items()}
        if last in sounds:
            return 1, [sounds[last], sounds[last] + "よ", last + "る", last + "れ"]
    elif (pos.startswith("godan") or pos == "yodan") and last in STEMS:
        return 1, STEMS[last]
    elif pos == "i-adjective" and last == "い":
        return 1, ("" if sound in ("し", "じ") else "し", "き", *ADJECTIVE)
    elif pos == "ku-adjective" and last == "し":
        return 1, ("く", "き", *ADJECTIVE)
    elif pos == "shiku-adjective" and last in "しじ":
        return 0, ("く", "き", *ADJECTIVE)
    elif pos == "ra-hen" and last == "り":
        return 1, "らるれ"
    elif pos == "na-hen" and last == "ぬ":
        return 1, ("な", "に", "ね", "ぬる", "ぬれ")
    elif pos == "sa-hen" and last == "す":
        return 1, ("せ", "し", "する", "すれ", "せよ")
    elif pos == "sa-hen" and last == "ず":
        return 1, ("ぜ", "じ", "ずる", "ずれ", "ぜよ")
    return 0, ()


def _forms(word, old, pos):
    """The classical forms of a word, in its old spelling and in the one of today: 答ふる, 答うる."""
    cut, endings = _endings(old, pos)
    for end in endings:
        yield old[:len(old) - cut] + end
        if old != word:
            yield word[:len(word) - cut] + end.translate(TODAY)


def _classical_forms(terms, words):
    godan = {text for entry in terms for word, reading, pos, _ in _written(entry) if pos.startswith("godan") for text in (word, reading)}
    found = {}
    for number, entry in enumerate(terms):
        # Rare words of today are not looked for in kana.
        in_kana = "classical" in entry.get("variety", ()) or entry.get("common", 0) >= COMMON
        for word, reading, pos, old_kana in _written(entry):
            # Sayings and words in katakana have no older form.
            if "〜" in word or not pos or len(word) > LONGEST or KATAKANA.search(word):
                continue
            ways = dict.fromkeys([word, reading] if reading and in_kana else [word])
            for old, text in _old_ways(word, reading, pos, old_kana, entry["kind"]):
                ways[text] = None
                if in_kana:
                    ways[old] = None
            for text in ways:
                # 書ける comes from 書く, which was no 書くる, but 立てる was 立つる beside 立つ.
                beside = pos == "ichidan" and text[-2:-1] in NIDAN and text[:-2] + NIDAN[text[-2]] in godan
                for form in _forms(word, text, pos):
                    kanji = KANJI.search(form)
                    if len(form) >= (2 if kanji else 3) and form not in words and not (beside and (form[-1] == "よ" or not kanji)):
                        found.setdefault((form, number), Old(form, number, word, reading, pos))
    return list(found.values())


def older_texts(terms):
    """The old spellings and the classical forms, each as a list of Old."""
    words = _known_words(terms)
    old, forms = _old_spellings(terms, words), _classical_forms(terms, words)
    seen = _in_modern_text(terms, {found.text for found in old + forms})

    def stays(found, often):
        """Whether a text doesn't get in the way of today's Japanese: をか and 会は would, をとこ and 思は don't."""
        if found.text in LEFT_OUT or f"{found.text} {found.word}" in LEFT_OUT:
            return False
        noun = WITH_PARTICLE.fullmatch(found.text)
        common = noun and words.get(noun[1], 0) or 0
        if common >= COMMON:
            often = 5 if terms[found.number].get("common", 0) > common else 0
        return seen[found.text] <= often

    return (
        [found for found in old if stays(found, max(10, 4 * terms[found.number].get("common", 0)))],
        [found for found in forms if stays(found, 1)],
    )
