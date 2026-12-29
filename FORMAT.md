# Entry format

The entries are stored in a neutral format. No app's own tags, codes, links or layout go in here. Each app gets its own exporter in `export/` that reads these files; Yomitan is the first.

All files are JSON Lines in UTF-8, one entry per line, sorted by `id`.

## Words: `entries/terms/*.jsonl`

A word is in the file named after the first kana of its reading (`shi.jsonl`, `ji.jsonl`), or in `other.jsonl` if it starts with something else.

| Field | Meaning |
|---|---|
| `id` | word and reading joined by `\|`; never changes once released. A second entry for the same word and reading, such as a band named after a common noun, ends in `\|2` |
| `word` | the leading spelling |
| `reading` | in hiragana; left out when it is the same as the word |
| `old_kana` | the reading as older texts spell or say it, a list: `["おもふ"]` for 思う, `["まらうど"]` for 客人. An exporter makes the old spellings from it (思ふ, 言ひ出す) and leaves out those that would get in the way of today's Japanese (some are listed in `export/not_old.txt`). A form can have its own. Not needed for verbs in う, which all had ふ, nor for a large っ, ゃ, ゅ or ょ, nor for readings from Chinese |
| `spellings` | other spellings with the same reading that share this entry |
| `forms` | other forms with a different reading that share this entry, as `[{"word": "方がよい", "reading": "ほうがよい"}]`. A form that inflects in another way than the entry has a `pos` of its own: `{"word": "乗す", "reading": "のす", "pos": "godan-su"}` under 乗せる, and `"pos": ""` if it doesn't inflect |
| `seldom` | those of the spellings and forms that usually stand for another word; looked up by them, this entry comes after the others: 先刻 is せんこく, and only now and then さっき |
| `usual` | the commoner reading, when this entry is for a rarer one |
| `kind` | `word`, `culture`, `place`, `work`, `person`, `name` or `idiom`. A `name` is a family name or a first name: one entry for each way to write it, under its commonest reading |
| `variety` | where or when the word is used, if it is not today's standard Japanese: a list with `classical`, `okinawan`, `hokkaido`, `tohoku`, `kanto`, `chubu`, `kansai`, `chugoku`, `shikoku` or `kyushu`. It speaks for the whole entry: an everyday word with a second, classical or local meaning has a second entry for it, and a word whose old use is only mentioned in the text has no `variety` |
| `text` | the explanation, as `{"en": "…", "ja": "…"}`; more languages can be added as more keys. `pt` (Brazilian Portuguese) is under way and missing from most entries; exporters leave those out |
| `facts` | a short line in the same shape for places, works and people, and for quoted lines and characters, such as “Novel, 1948, by {太宰治\|だざいおさむ}”. For names it says what kind of name it is and how else it is read: “Family name. Also read なかだ” |
| `also_read` | for names: the other readings that `facts` tells about, as a list. They have no entry of their own, and apps don't find the name by them |
| `related` | a list of related words, which an exporter turns into links where it can |
| `pos` | how the word inflects (`ichidan`, `godan-ru`, `i-adjective`, `suru`, `kuru`), for apps that look up conjugated forms; left out when it doesn't. Verbs in ずる count as `suru`. Classical words have `yodan` (only for those in ふ; the others are written like today's `godan` verbs), `shimo-nidan`, `kami-nidan`, `ra-hen`, `na-hen`, `sa-hen`, `ku-adjective` or `shiku-adjective` |
| `common` | how common the word is, from 0 to 100, for sorting. Below 0 (-300 to -215) the entry comes after all others for the same text, so that an old or local word, or a name, never stands above an everyday word |
| `rules` | version of the writing rules the text was written under |

## Kanji: `entries/kanji.jsonl`

| Field | Meaning |
|---|---|
| `id`, `char` | the character |
| `text` | the explanation, as above |
| `on`, `kun` | lists of readings |
| `similar` | list of characters that are easily confused with it |
| `strokes` | number of strokes |
| `level` | 漢検 level; left out when the kanji has none |
| `rules` | as above |

Some ids are compatibility characters that Unicode normalization would turn into other kanji, so never normalize them.

## Text

- Plain text with one kind of markup: `{漢字|かんじ}` puts a reading over a word. An app without furigana shows it as 漢字 (かんじ).
- The text makes sense on its own. It never mentions an app, the layout, a link or another entry.
