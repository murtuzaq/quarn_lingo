# Most common Quranic words: research notes

## Short answer
The 400-500 word figure holds up as a target, with one correction to how I first stated it. Combining the Quranic Arabic Corpus's noun/particle list and its separate verb list gives 74,122 counted words (the Quran has about 77,400):

| Words learned | Share of the Quran's words |
|---|---|
| 50 | 45.4% |
| 100 | 55.4% |
| 200 | 65.5% |
| 269 | 70% |
| 300 | 71.7% |
| 400 | 76.0% |
| 500 | 79.2% |
| 531 | 80% |
| 800 | 85.3% |
| 1000 | 87.8% |
| 1232 | 90% |

So about 270 words reach 70% and about 530 reach 80%. Your 400-500 range lands at 76-79%. In the top 500, 164 are verbs and 336 are nouns, particles and pronouns.

Coverage of words is not the same as understanding the meaning. The very top ranks are glue words (min, fi, inna, 'ala, alladhi, la, ma, qala, kana). Content words you need to follow a verse take over after roughly rank 40.

The long tail is steep: 1,654 of the 3,680 noun lemmas and a large share of the 1,475 verbs occur only a handful of times. That is why a top-500 target is sensible.

## A correction to my first pass
My first scrape was only the corpus's lemma table, which silently excludes verbs (قَالَ and كَانَ are not in it). That gave 54,766 words and made 500 lemmas look like 85.7% coverage. That number was too high. Verbs live in a separate corpus list, now scraped too, and the table above includes both.

## Caveats
- A "word" here is a lemma (dictionary form). Plurals, cases and tenses of one lemma are grouped. Verbs are grouped by root and verb form (I to X), so one root can appear as several entries (for example أَتَى and آتَى).
- The corpus splits written words into segments, so prefixes (wa-, bi-, al-) and attached pronouns are not counted here. You will need to learn those as a small separate set of about 20 items.
- About 3,300 words (4%) of the Quran's roughly 77,400 are not in either list. I haven't tracked down which, and it doesn't change the picture.

## Source and data
- Source: Quranic Arabic Corpus, [Lemmas by Frequency](https://corpus.quran.com/lemmas.jsp) and [Verb Concordance](https://corpus.quran.com/verbs.jsp), read on 2026-12-12.
- [data/lemmas.csv](../data/lemmas.csv): 3,680 rows of rank, Arabic lemma with diacritics, Buckwalter transliteration, frequency, part of speech. No English meanings.
- [data/verbs.csv](../data/verbs.csv): 1,475 rows of rank, Arabic verb, root, form, frequency, English translation.
- Scrapers: [scripts/scrape_lemmas.py](../scripts/scrape_lemmas.py) and [scripts/scrape_verbs.py](../scripts/scrape_verbs.py). Both check the parsed row count against the page total.
- Licensing: the corpus says its data is for research use under the GNU General Public License, non-commercial, with citation. Fine for a personal learning app. Cite the corpus (Dukes and Habash) if you share it.
- Not downloaded: the full morphology file (corpus.quran.com/download) needs a contact email entered into a form. I did not submit one for you.

## Top 30 combined
| Rank | Word | Count | Part of speech | Meaning | Cumulative |
|---|---|---|---|---|---|
| 1 | مِن | 3226 | Preposition |  | 4.4% |
| 2 | ٱللَّه | 2699 | Proper noun |  | 8.0% |
| 3 | فِى | 1701 | Preposition |  | 10.3% |
| 4 | إِنّ | 1682 | Accusative particle |  | 12.6% |
| 5 | قَالَ | 1618 | Verb (form I) | to say | 14.7% |
| 6 | عَلَىٰ | 1445 | Preposition |  | 16.7% |
| 7 | ٱلَّذِى | 1442 | Relative pronoun |  | 18.6% |
| 8 | لَا | 1364 | Negative particle |  | 20.5% |
| 9 | كَانَ | 1358 | Verb (form I) | to be | 22.3% |
| 10 | مَا | 1266 | Relative pronoun |  | 24.0% |
| 11 | رَبّ | 975 | Noun |  | 25.3% |
| 12 | إِلَىٰ | 742 | Preposition |  | 26.3% |
| 13 | مَا | 704 | Negative particle |  | 27.3% |
| 14 | مَن | 606 | Relative pronoun |  | 28.1% |
| 15 | إِن | 578 | Conditional particle |  | 28.9% |
| 16 | أَن | 578 | Subordinating conjunction |  | 29.7% |
| 17 | إِلَّا | 558 | Restriction particle |  | 30.4% |
| 18 | ءَامَنَ | 537 | Verb (form IV) | to believe | 31.1% |
| 19 | ذَٰلِك | 520 | Demonstrative pronoun |  | 31.8% |
| 20 | عَن | 465 | Preposition |  | 32.5% |
| 21 | أَرْض | 461 | Noun |  | 33.1% |
| 22 | قَد | 406 | Particle of certainty |  | 33.6% |
| 23 | إِذَا | 405 | Time adverb |  | 34.2% |
| 24 | قَوْم | 383 | Noun |  | 34.7% |
| 25 | ءَايَة | 382 | Noun |  | 35.2% |
| 26 | عَلِمَ | 382 | Verb (form I) | to know | 35.7% |
| 27 | أَنّ | 362 | Accusative particle |  | 36.2% |
| 28 | كُلّ | 358 | Noun |  | 36.7% |
| 29 | لَم | 353 | Negative particle |  | 37.2% |
| 30 | جَعَلَ | 340 | Verb (form I) | to make | 37.6% |

## What is still missing
1. **English meanings for nouns and particles.** The verb list has them, the lemma list does not. Options: the corpus's per-lemma dictionary pages (scrapable), the full morphology download (needs your email), or the quran.com word-by-word API.
2. **Roots for nouns.** Needed for root-family exercises. Also from the dictionary pages or the morphology download.
3. **Verse links.** Needed for fill-in-the-blank with real verses and for example phrases made only of words you already know.
4. **Learning order.** Raw frequency puts particles first. We should group the top 500 into lessons of about 8 words and mix in content words early.

## Suggested next steps
1. Pick the gloss source and add a `meaning` column to the noun list, for the top 500 only. I suggest the corpus dictionary pages, so nothing needs your email.
2. Build one merged `top500.csv` (word, type, root, meaning, frequency, cumulative coverage) as the app's seed data.
3. Design the skill tree: lessons, categories, and the 0-100% mastery meter.
