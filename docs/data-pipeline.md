# Data pipeline

All generated files are committed except `data/source/` (raw downloads, git-ignored). To rebuild from scratch, put these in `data/source/`:

| File | Where from | Used by |
|---|---|---|
| `ar.json`, `uth.json`, `en.json` | `https://api.alquran.cloud/v1/quran/` + `quran-simple-clean`, `quran-uthmani`, `en.sahih` | `build_stage1_sentences.py`, `build_stage1_spotlight.py` |
| `morph.txt` | `https://raw.githubusercontent.com/mustafa0x/quran-morphology/master/quran-morphology.txt` (a fork of the Quranic Arabic Corpus morphology v0.4, GNU GPL, cite Dukes and Habash) | `build_stage1_spotlight.py` |

| Script | Output |
|---|---|
| `scripts/scrape_lemmas.py` | `data/lemmas.csv` (noun, particle and pronoun lemmas with frequency) |
| `scripts/scrape_verbs.py` | `data/verbs.csv` (verbs with frequency and meaning) |
| `scripts/build_stage1_sentences.py` | `data/stage1_sentences.json` (short verses for the Fill in the blank game) |
| `scripts/build_stage1_spotlight.py` | `data/stage1_spotlight.json` (high-profile verses per word, from `data/priority_verses.csv`) |

`data/priority_verses.csv` is the ranked list of high-profile verses (Fatiha, the last 15 surahs of Juz 30, then famous duas). Edit the order or add rows, then re-run `build_stage1_spotlight.py`. Any word with fewer than 6 verses is topped up with the shortest verses it appears in, labelled "More places in the Quran".
