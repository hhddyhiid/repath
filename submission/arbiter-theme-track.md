# Arbiter Hacks V1 — Theme Track submission copy

**Event:** Arbiter Hacks V1 (Devpost, https://arbiter-hacks-v1.devpost.com/)
**Track:** Theme Track — *Rethinking Waste* (one submission, one track)
**Deadline:** 20 December 2026, 9:00 pm PST (21 December, 1:00 pm HKT)
**Team:** solo (allowed: 1–4)
**Required artifacts:** public repo · 2–3 min demo video · written description · theme paragraph

---

## Title

**Repath — the second route for everything you throw away**

## Elevator line (one sentence)

Type what you're holding — in English or Korean — and Repath tells you the one waste
stream it belongs in *where you live*, shows the rule and its source that decided it, and
counts the landfill and CO₂e avoided — and says “check locally” instead of guessing when
it doesn't know.

## The theme paragraph (required, one paragraph)

**Problem targeted:** household recycling fails on contamination, not on intent — one
greasy pizza box, one battery, or one “compostable” cup in the wrong stream can reject a
whole collection load, and the rules differ enough between cities that people cannot
learn them once. Repath attacks the decision at the moment it is made: it maps a
free-text item to one of 15 material streams, applies the local policy rules for the
user's city (Seoul, Hong Kong, or a generic EU municipality), and refuses to guess when
the description is too vague.
**How I would measure whether it worked:** primary metric — the contamination rate of
the streams a pilot school or housing estate puts out, measured by auditing 100 items
per week and counting wrongly sorted ones; secondary — kg routed away from general
waste per participating household; guardrail — the abstention rate, because if the
system starts guessing instead of asking, contamination will rise even while “items
routed” goes up.

## What it does

* **Single item:** free-text description (English or Korean) → route (e.g.
  *General waste — volume-rate bag (종량제 봉투)*), where to take it, numbered prep
  steps, a caution, and the exact rule id and `source_url` that decided it.
* **City profiles:** the same item can route differently by city, because local policy
  is data (`data/rules.json`), not code. Seoul also gets local route names (재활용 정거장,
  종량제 봉투), a bottle-deposit route (공병 보증금) and a Korean interface.
* **Conflict guards:** Seoul's exclusion list (bones, shells, onion peel, tea bags,
  aluminium foil, toys, hangers, toothbrushes, CD/DVD, cling film, rubber gloves, broken
  LED lamps) is enforced *before* the model's material guess, each guard carrying the
  municipal `source_url` that says why.
* **Condition-aware:** `old smartphone working` is offered for reuse; `broken glass cup`
  is wrapped and binned; a bare `mattress` books a bulky pickup instead of being donated.
* **Honest uncertainty:** ambiguous nouns (`cup`, `bag`, `jar`) trigger one material
  question; vague descriptions and material-with-no-object (“some plastic junk”) return
  “Check your local service” with no fake confidence.
* **Batch mode:** paste a clear-out list (up to 25 lines) → table of routes plus totals.
* **Impact counter:** kg diverted and a kg CO₂e **range** per item and in aggregate, with
  the factor, its range and its source stated in the payload.

## How it was built

* **Classifier:** multinomial Naive Bayes over words, word bigrams and character
  trigrams, plus a 562-entry synonym lexicon — trained from 640 hand-labelled household
  items across 15 streams (238 of them Korean). Trains in 0.2 s, ships as a JSON file.
* **Rule engine:** per-profile ordered rules (text rules → condition rules → base route)
  with a trace entry — rule id, note and `source_url` — for each decision.
* **Impact model:** per-stream CO₂e factors as low/mid/high ranges with per-category
  default masses, exposed in the response with a source link so anyone can recompute it.
* **Server:** Python standard library only (`http.server`, `sqlite3`), with input limits,
  per-IP rate limiting, JSON error envelopes, static file traversal protection and
  security headers (CSP without inline script/style, `nosniff`, `no-referrer`, `DENY`).
* **Client:** vanilla JS single page, responsive, keyboard accessible, PWA shell, with a
  complete English/Korean interface and Korean material names.
* **Tests and CI:** 159 `unittest` cases — unit, rule, guard, API, end-to-end, and two
  25-item Seoul regression sets in both languages — at 92% coverage of `app/`, run by
  GitHub Actions with a 70% coverage floor. Both evaluation scripts exit non-zero below
  their floors, so the regression step can actually fail.

## Challenges

* **Wrong-but-confident is worse than unknown.** Early versions answered every input
  with high confidence. A coverage floor, a confidence floor and a vague-noun guard turned
  the failure mode into an honest “check locally”.
* **The flagship example was wrong.** The first build sent a greasy pizza box to food
  waste. Korean district guidance says 종량제 (paid rubbish bag) for contaminated board,
  종이류 for clean board. Fixing it meant splitting one rule into two, adding the source
  link, and writing the 25-item bilingual baseline so it could not regress silently.
* **Policy vs. model.** Greasy cardboard is 종량제 in Seoul, landfill in Hong Kong and
  bio-waste in the EU profile. Keeping those apart is why one dropdown changes the answer
  without retraining.
* **Korean is not English.** Hangul has no spaces inside a word and NFKD decomposition
  splits syllables into jamo, which silently broke every lexicon lookup until the
  tokenizer and the normaliser were fixed.

## Accomplishments

* **Seoul, two fixed 25-item sets: 25/25 English and 25/25 Korean on each**, zero wrong
  answers — one set built in round 1, one written from the Seoul 2025 criteria and absent
  from the training corpus (a test asserts that). Every answer traced to its source.
* 97.2% accuracy on a 71-item holdout, reported alongside the caveat that it is
  in-distribution.
* 14 of 15 deliberately vague descriptions are refused rather than guessed — the metric
  that protects a recycling stream.
* Zero third-party dependencies: `./run.sh` and it runs, offline, in under a second.
* 182 tests, all passing, in about 2.3 s — including the failure paths, not just the
  happy path — with CI on every push.

## What I learned

That the hard part of a waste tool is not classification, it is **refusing to answer**.
That a rule id *and* a source URL in the API response is worth more to a municipality
than another percentage point of accuracy. And that a “known bug” is only closed when
it becomes a test.

## What's next

* Photo input via an on-device classifier (the obvious gap: a user holding a mystery object).
* Five more city rule packs, each checked against a municipal source before shipping.
* Rule-pack versioning so a municipality can pin a release and diff it before adopting it.
* A school dashboard: class totals, contamination trend, printable weekly report.

---

## Judge path (paste into the submission's “try it” field)

```
1) Run ./run.sh (Python 3.10+, no dependencies) → http://127.0.0.1:8000
2) Type "greasy pizza box" → General waste — volume-rate bag (종량제 봉투), rule seoul-greasy-pizza-box
3) Type "clean pizza box" → Paper and cardboard recycling (종이류), rule seoul-clean-pizza-box
4) Switch city profile to Hong Kong → General waste (landfill) for the greasy box; EU → bio-waste
5) Type "cup" → one material question; click Glass → Glass bottle bank (재활용 정거장)
6) Type "some plastic junk" → Check your local service (abstains)
7) Type "소주병" → Bottle deposit return (공병 보증금)
8) Paste a list into "Route a whole bag" → table + totals; "Reset demo" clears the counter
9) make test → 182 tests OK; make eval-seoul → fixed 25 and unseen 25 each EN 25/25 / KO 25/25,
   and 25 paraphrases at EN 22/25 / KO 12/25 with no wrong answers
```

## Links (fill at submission time)

| Artifact | Value |
|---|---|
| Public repository | _to be created from this archive (MIT `LICENSE` included)_ |
| Demo video (2–3 min) | _record following `docs/DEMO_SCRIPT.md`, upload unlisted to YouTube_ |
| Hosted demo | _deploy with `render.yaml` or `Dockerfile`; paste the HTTPS URL here_ |

## Compliance notes

* Eligibility for this event: **ages 13+, students only**, solo or team of 1–4 — this
  entry is a solo project.
* One submission, Theme Track only.
* All code and data in the repository were written for this entry; no third-party code
  is vendored, and no external API is required at runtime. City rules cite their public
  guidance sources in `source_url`; `docs/DATA_SOURCES.md` lists them.
* The demo has no accounts, collects no personal data, and stores only item text, route
  and estimate in a local SQLite file; `POST /api/reset` deletes every row.
