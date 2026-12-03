# Repath — the second route for everything you throw away

**For:** anyone standing over a bin, and the schools or housing estates that want fewer contaminated loads.
**What:** tell it what you're holding — in English or Korean — and it names the right stream for your city, explains the rule behind the answer, and counts the landfill and CO₂e you avoided.
**Why it exists:** recycling fails on contamination, not on intent. The single most expensive mistake in a household bin is a *confident wrong answer*, so Repath is built to say “I don't know — check” rather than guess.

> Hackathon entry: **Arbiter Hacks V1 — Theme Track (“Rethinking Waste”)**.
> Submission copy, the required problem/measurement paragraph and the 90-second judge path are in [`submission/arbiter-theme-track.md`](submission/arbiter-theme-track.md).

CI lives in [`.github/workflows/ci.yml`](.github/workflows/ci.yml): compile check → 182 tests with a 70% coverage floor → both evaluations, and **both evaluations can now fail** (an accuracy below the floor exits non-zero).

[![CI](https://github.com/hhddyhiid/repath/actions/workflows/ci.yml/badge.svg)](https://github.com/hhddyhiid/repath/actions/workflows/ci.yml)

---

## 1. See it in 30 seconds

No account, no API key, no install step beyond Python 3.10+ (standard library only).

```bash
cd repath                # from the submitted archive, or your fork
./run.sh                 # or: make dev      → http://127.0.0.1:8000
```

First run trains the model from the shipped corpus (about 0.2 s) and opens the app.
Docker path: `docker build -t repath . && docker run -p 8000:8000 repath`.

Then type `greasy pizza box` and press **Route it**:

```
General waste — volume-rate bag (종량제 봉투)     ← Seoul profile
Where: Volume-rate bag (종량제 봉투) sold at any convenience store
Why:   기름 오염 → 종량제 봉투. A greasy or food-soaked pizza box is not 종이류
       and not 음식물쓰레기: it goes in the paid volume-rate bag.
                                         rule: seoul-greasy-pizza-box
Saves: 0.2 kg item · 0 kg diverted · 0 kg CO₂e — correct: this box cannot be recycled
```

Now change one word — `clean pizza box`:

```
Paper and cardboard recycling (종이류)          ← same model, different rule
Why: A clean pizza box is 종이류: flatten it, keep it dry, paper bin.
                                         rule: seoul-clean-pizza-box
Saves: 0.2 kg diverted · 0.34–0.8 kg CO₂e (est.)
```

That pair is the whole product. A confident “it's cardboard” sends greasy board into the paper stream and contaminates the bale; a confident “it's food waste” is simply wrong in Korea. The rule engine knows the difference, and says which rule decided.

Switch the city profile to **Hong Kong** and the greasy box stays general waste; switch to **generic EU** and it becomes bio-waste. The model is unchanged, the local rule file differs.

## 2. What judges can do without instructions

The demo page is built for a 90-second evaluation, not for a signup funnel:

| Judge action | What happens |
|---|---|
| Type any household item and press Enter | Answer in well under 100 ms, with steps, rule trace and a CO₂e range |
| Type it in Korean (`소주병`, `음식물 묻은 스티로폼`) | Same answer path — both fixed Seoul sets are 25/25 in both languages |
| Press the **한국어 / English** button | The whole page switches language; category names switch too (Seoul's names, not a translation) |
| Click an example chip | Same path, no typing needed |
| Switch city profile | Same item, different (correct) answer — proves rules are data, not hardcoded |
| Type `cup` / `bag` / `box` | The app asks one material question instead of guessing |
| Type `the blue thing from the kitchen` or `some plastic junk` | The app abstains: “Check your local service”, with no fake confidence |
| Type `fish bones` or `clam shells` | 종량제 (volume-rate bag) — the conflict guard, not a 1.00 guess at “compost” |
| Paste a list into **Route a whole bag** | Table of routes with totals for up to 25 items |
| Press **Reset demo** | Counter returns to zero; nothing else to clean up |

## 3. Architecture — the *Read → Route → Reason* pipeline

```mermaid
flowchart LR
    A[Browser<br/>vanilla JS + PWA shell] -->|POST /api/analyze| B[HTTP API<br/>http.server + security headers]
    B --> C[RepathService<br/>orchestration]
    C[RepathService<br/>orchestration]
    C --> D[Classifier<br/>Naive Bayes + lexicon<br/>English + Korean]
    C --> E[Rule engine<br/>profiles: Seoul / HK / EU<br/>guards → text rules → condition rules<br/>every rule has a source_url]
    C --> F[Impact model<br/>CO2e ranges]
    C --> G[(SQLite<br/>demo counter)]
    D -->|15 material streams + confidence| C
    E -->|route, steps, where, trace| C
    F -->|kg diverted, kg CO2e range| C
```

Four decisions made the shape:

1. **Model and rules are separate.** The classifier answers *what is this*; the rule engine answers *where does it go here*. Retraining is not needed to add a city — `data/rules.json` is enough.
2. **Condition is a third input, not a hidden assumption.** `working`, `worn`, `broken` and `dirty` are read from the text, stripped before classification, and only then applied. When nothing is said the condition is `unknown`, so a bare “mattress” books a bulky pickup instead of being donated.
3. **Standard library only.** `http.server`, `sqlite3`, `json`, `math`. A judge can read every line, and the demo cannot die because a dependency resolved differently on their machine.
4. **The trace is data, not prose.** Every answer carries the rule id that decided it (`seoul-greasy-pizza-box`, `base:hongkong:metal`) and, where the rule came from a city document, its `source_url`, so the UI, the tests and a municipality can all point at the exact reason.

Failure paths are documented and tested in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): unknown item → abstain; ambiguous → ask; low confidence → “check locally”; server error → JSON error envelope, never a stack trace.

**The guard layer** is the round-2 addition. A label can only be as precise as its sentence, so a text rule that recognises `fish bones` used to be the only thing standing between a 1.00 “compost” answer and a contaminating bin. Each profile can now carry narrow `guards` that are evaluated *before* text rules: an object Seoul excludes from a stream (bones, shells, onion peel, tea bags, foil, toys, hangers, toothbrushes, CD/DVD, cling film, rubber gloves, broken LED lamps) maps to 종량제 with its own `source_url`, whatever the classifier thought the material was. Guards are word- and phrase-based and deliberately exclude lookalikes (`cd player`, `battery-powered toothbrush`, `랩탑`).

## 4. Features (and the “so what”)

| Feature | So what |
|---|---|
| 15-stream classifier with confidence | One input box covers the whole house, not a dropdown of 15 categories |
| English **and Korean** input | Hangul is tokenised, n-grammed and lexicon-backed — the Seoul profile works in Seoul |
| Korean **interface** (i18n) | The page, the labels and the material names switch to Korean with one button |
| Character n-grams | Handles words the corpus never saw (`cardigan`, `clamshell`) instead of failing on them |
| 562-entry lexicon, 640 training items (238 Korean) | Real product names (`air fryer`, `양파망`, `fairy lights`) resolve without a giant dataset |
| Conflict guards for Seoul's exclusion list | `fish bones`, `clam shells`, `egg shells`, `tea bags`, `onion peel`, `aluminium foil`, `plastic toy`, `toothbrush`, `CD` cannot land in compost or packaging |
| Condition-aware routing | `old smartphone working` is donated; `broken glass cup` is wrapped and binned |
| Three city profiles with sourced rule overrides | The same greasy box is 종량제 in Seoul, landfill in Hong Kong, bio-waste in the EU |
| Bottle deposit route (공병 보증금) | 소주·맥주 bottles go back to a shop counter, not just a bottle bank |
| Clarifying question for ambiguous nouns (`cup`, `bag`, `jar`) | Kills the classic “compostable cup in the paper bin” mistake |
| Abstention on vague input | 14 of 15 deliberately vague descriptions get “check locally” rather than a confident wrong bin, and an ambiguous noun gets one material question instead of a dead end |
| Batch mode | A school clear-out or a household audit takes one paste, and produces the numbers a teacher can report |
| Impact ranges + source per factor | “0.34–0.80 kg CO₂e” instead of a fake decimal |
| Security headers, per-visitor rate limit, 64 KB body cap | The thing can face the open internet; CSP is strict enough to forbid inline script and style |
| PWA shell | Works on a phone home screen; the API stays online-only, which the UI states |

## 5. Numbers (real, reproducible)

```
$ make test
Ran 182 tests in 2.26s
OK
Coverage (app/, coverage.py): 92%

$ make train
{"samples_seen": 640, "classes": 15,
 "holdout": {"samples": 71, "accuracy": 0.9718,
             "weak_labels": {"battery": {"correct": 5, "total": 6}}}}

$ make eval
{"holdout":            {"samples": 71, "correct": 69, "accuracy": 0.9718},
 "vague_input":        {"samples": 15, "abstained": 14, "answered": 1, "abstention_rate": 0.933},
 "descriptive_input":  {"samples": 11, "answered": 9, "abstained": 2, "answered_wrong": 0,
                        "correct": 9, "accuracy_when_answered": 1.0,
                        "accuracy_over_all_samples": 0.818}}
PASS: holdout, abstention and descriptive floors met

$ make eval-seoul
baseline  data/seoul_baseline.jsonl  (25 items)
  EN  correct 25/25  wrong 0  abstained 0  floor 25
  KO  correct 25/25  wrong 0  abstained 0  floor 25
fresh     data/seoul_fresh.jsonl  (25 items)
  EN  correct 25/25  wrong 0  abstained 0  floor 20
  KO  correct 25/25  wrong 0  abstained 0  floor 15
natural   data/seoul_natural.jsonl  (25 items)
  EN  correct 22/25  wrong 0  abstained 3  floor 20
  KO  correct 12/25  wrong 0  abstained 13  floor 10
PASS: every Seoul floor met, no confident wrong answers
```

Read those honestly:

* The holdout is **in-distribution** — written by the same author as the training corpus, so 97% is an upper bound, not a claim about the real world. It is two misses, both genuinely ambiguous without a rule: `juice box with a straw` (composite vs carton) and `toothbrush with a battery inside` (e-waste vs battery). The rule layer answers both correctly, which is why the model number is not the one the product ships on.
* The **fixed 25** (`data/seoul_baseline.jsonl`) is the round-1 question set. The rules and the guard layer were extended against it, so 25/25 here is a **coverage claim**: those 25 are covered, and a rule change that breaks one fails CI.
* The **unseen 25** (`data/seoul_fresh.jsonl`) is the round-2 set, written from the Seoul 2025 표준 배출기준. It is **not in `train.jsonl` or `holdout.jsonl`** — `tests/test_seoul_fresh.py` asserts that verbatim overlap is zero, and ten round-1 corpus rows that happened to share a wording (`newspaper`, `beer bottle`, `shampoo bottle`, `신문지`, `맥주병`…) were removed for that reason — and it is the number that speaks to generalisation: **EN 25/25, KO 25/25, zero wrong answers, zero abstentions**. It was also the specification for this iteration's fixes, so treat it as "these documented categories are now covered", not as an independent audit. A third set written by someone else is the next test, and the guards exist to make that next test boring.
* The edge-case set is the interesting one: on descriptions that cannot be answered (`some plastic junk`), the system abstains instead of guessing, which is the behaviour that actually protects a recycling stream. 14 of the 15 are abstentions; the fifteenth is `the packaging from yesterday`, answered as general waste, which is where mixed packaging belongs anyway.
* The **paraphrase 25** (`data/seoul_natural.jsonl`) was written in round 3 for the failure that set exposed: asked in ordinary sentences, the v3 build said "check locally" on 44% of English items. It is allowed to abstain and never to answer wrong; its floors are English 20/25 and Korean 10/25. Korean paraphrases remain the weak half — everyday Korean carries the verb and the particle inside the sentence (`이모가 만든 잼 병`), and the coverage score still treats those words as unknown, so half of them come back as abstentions rather than answers. That is honest and safe, not solved.
* Both evaluation scripts now **exit non-zero** when a floor is missed (`tests/test_evaluators.py` proves it), so CI can fail on a regression instead of printing a smaller number and staying green.
* Every number above is produced by scripts in the repo, not copied from a notebook; the raw runs are saved in `docs/test-output.txt` and `docs/train-output.txt`.

### Before / after

| Question set | Round-2 build (v2) | Round-3 build (v3) | This build (v4) |
|---|---|---|---|
| Fixed 25, English | 25/25 | 25/25 | **25/25** |
| Fixed 25, Korean | 25/25 | 25/25 | **25/25** |
| Unseen 25, English | 11/25 correct, **10 wrong** (9 at ≥0.79 confidence) | 25/25 | **25/25**, 0 wrong |
| Unseen 25, Korean | 6/25 correct, 4 wrong, **15 abstained** | 25/25 | **25/25**, 0 wrong |
| Reviewer's paraphrase set (v3: EN 11 correct / 3 wrong / 11 abstained of 25; KO 19 / 2 / 4) | — | measured | see the paraphrase 25 below |

The round-2 review's root cause was not the model: 12 training labels and 9 lexicon
entries contradicted the Seoul criteria (`fish bones → food_scraps`, `aluminium foil →
metal`, `plastic toy → plastic_rigid`, `cling film → plastic_film`, `egg shells / tea
bags / chicken bones → food_scraps`, `chip bag → composite`, `tetra pak → composite`,
`랩 → plastic_film`, `껍질 → food_scraps`…). Those are corrected, the corpus grew from
379 to 566 items (75 → 220 Korean), and the conflict guards now make the same mistake
impossible to repeat for a paraphrase.

Three smaller answers changed for the better: `dead christmas fairy lights` is now
routed to e-waste instead of abstaining; `cracked phone screen protector` abstains
instead of being answered as e-waste; and a bare `pizza` is food waste again
(`seoul-pizza-food`) instead of being called cardboard at 1.00 confidence.

### What round 3 changed (v3 → v4)

The round-3 review kept the build at 82/100 and named five things to fix before
submission. All five are fixed, each with a test:

1. **A broken appliance could be offered for donation** (R-P1-8). `BROKEN_WORDS` only
   knew `not working`, so `my electric toothbrush stopped working` read `working` as a
   good-condition word. Negated and stopped forms (`stopped working`, `won't turn on`,
   `no longer works`, `doesn't work`, `안 켜지는`, `작동하지 않는`…) are their own
   phrases, and `working` itself now refuses those contexts with a negative lookbehind.
2. **`전동 칫솔` went in the volume-rate bag** (R-P1-9). The manual-toothbrush guard
   deliberately lets `전동` through; nothing caught it on the other side. A new
   `seoul-electric-toothbrush` rule sends it to 초소형 전자제품 and corrects the category
   to `e_waste` — text rules can now carry `sets_category`, like guards.
3. **A broken tube went to the hazardous box** (R-P1-10). `깨져 버린 형광등` is
   small-quantity 종량제; the lamp box refuses broken tubes. `seoul-fluorescent-broken`
   splits on `깨진/깨져/산산조각/broken/cracked` and leaves intact tubes on the old path.
4. **English paraphrases got "check locally"** (R-P1-11). Three causes, three fixes:
   English function words were counted as object features, Korean particles were glued
   to their nouns (`주말에` never matched `주말`), and the corpus was written as a
   keyword list. `the bag the bread came in` is now the same item as `bread bag`: 74
   natural use/container sentences were added to the corpus (640 items, 238 Korean),
   30 lexicon entries, and English stop words plus Korean particle stripping were added
   to the feature and coverage paths. An abstention on an everyday noun now asks one
   material question (`the mat we sit on at the park` → "What is the mat made of?"),
   with clarifiers for tray, tube, packet, poster, folder and mat. A paraphrase set
   (`data/seoul_natural.jsonl`) is now part of `make eval-seoul` and of CI.
5. **The README's own commands did not run in the pushed repo** (R-P1-12). `cd
   hackathon-proto-a` → `cd repath`, and the CI badge is real now.

P2 as well: an emptied toothpaste tube goes out as 합성수지 용기류 (`치약 튜브`,
`a toothpaste tube squeezed empty`). While re-testing paraphrases, ten more real gaps
surfaced and were closed with sourced rules: envelopes read as plastic bags, wine
bottles read as deposit bottles, corks and marker pens read as their material, torn
garments offered to the clothing bank, potato peel sent to compost, and `에어캡 봉투`
(padded mailer) read as loose bubble wrap.

Measured effect on the paraphrase set: English **20/25 → 22/25 correct, 0 wrong, 3
abstentions**; Korean **10/25 → 12/25 correct, 0 wrong**, the rest abstentions. The
reviewer's own blind set was not available to test against, so this is the same kind of
question, not the same question.

## 6. Quickstart

```bash
cd repath
make dev          # http://127.0.0.1:8000
make test         # 182 tests
make eval         # holdout + vague + descriptive report
make eval-seoul   # three Seoul 25-item sets (covered, unseen, paraphrased), EN + KO
make demo         # scripted API tour (text output, no browser)
```

Requirements: Python 3.10+ (tested on 3.12). No third-party packages. `PORT` and `HOST` environment variables are optional.
No `make` on your machine? Every target has a direct equivalent: `python3 -m app`, `python3 -m unittest discover -s tests -t .`, `python3 -m app.train`, `python3 scripts/evaluate.py`, `python3 scripts/evaluate_seoul.py`, `python3 scripts/demo_tour.py`.

## 7. Project layout

```
app/        text features, Naive Bayes, rule engine, impact model, SQLite store, HTTP API
data/       training (640 items, 238 Korean) + holdout + edge-case corpora, lexicon (562 entries),
            city rules with Seoul's conflict guards, impact factors,
            seoul_baseline.jsonl (round-1 25), seoul_fresh.jsonl (round-2 25, unseen)
            and seoul_natural.jsonl (round-3 paraphrase 25)
web/        single-page client (vanilla JS), styles, PWA manifest and service worker
scripts/    demo tour, evaluation report, Seoul baseline scorer, demo seeder
tests/      182 unittest cases (unit, rules, guards, API, evaluator exit codes,
            Seoul baseline EN+KO, unseen Seoul set EN+KO, paraphrase set EN+KO,
            round-3 regression cases)
docs/       architecture, impact model, demo script, judge Q&A, data sources
.github/    CI: compile check → tests with 70% coverage floor → both evaluations
```

## 8. API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | liveness + model size |
| GET | `/api/catalog` | profiles, categories, routes, model metadata, `rules_version` |
| GET | `/api/stats` | demo counter totals + recent decisions |
| GET | `/api/demo` | example items used by the UI chips |
| POST | `/api/analyze` | `{item, profile?, condition?, kg?, category?}` → routed decision |
| POST | `/api/batch` | `{text, profile?}` → up to 25 items, with totals |
| POST | `/api/reset` | clears the demo counter |

Every analysis returns `condition` plus `condition_source` (`stated` / `inferred` / `default`), the rule trace with `source_url`, and an impact block with a point estimate and a range (`co2e_low`, `co2e_high`, `factor_range`).

Errors are always `{"error": {"code", "message"}}` with a 4xx/5xx status. Bodies over 64 KB are rejected; each visitor is limited to 120 requests/minute. Behind a reverse proxy (Render, Fly, nginx) the limiter keys on the first address in `X-Forwarded-For`, so one judge cannot exhaust another's budget — or a visitor cannot dodge the limit with a forged header when `REPATH_TRUST_PROXY=0`.

## 9. Configuration and deployment

Deliberately minimal — there is nothing to configure to run the demo.

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `8000` | HTTP port |
| `HOST` | `127.0.0.1` | bind address (Docker and Render set `0.0.0.0`) |
| `REPATH_QUIET` | unset | set to `1` to silence request logs |
| `REPATH_TRUST_PROXY` | `1` | `0` ignores `X-Forwarded-For`; do that when the app is exposed directly |

Three ways to put it online, all of them one command:

| Route | Command | Notes |
|---|---|---|
| Render | connect the repo, `render.yaml` is detected | free plan, HTTPS, health check on `/api/health` |
| Docker anywhere | `docker build -t repath . && docker run -p 8000:8000 repath` | image trains at build time, starts with an empty counter |
| Any VM | `./run.sh 8000` behind Caddy/nginx | TLS terminates at the proxy; the app sends CSP, `X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`, `Permissions-Policy` itself |

City rules live in `data/rules.json`; impact factors in `data/impact.json`; both are plain JSON, editable without touching code.

## 10. Privacy

Three lines, because a demo counter is all this stores:

* The app stores **the item text you typed, the route it was given, and the estimated kg** in a local SQLite file, so the demo counter can add up. Nothing else — no account, no IP, no free-text chat log.
* There is no sign-in and no third-party analytics or font/script call: the page loads only files from the same origin.
* `POST /api/reset` (the **Reset demo** button) deletes every stored row; deleting `var/` does the same.

## 11. Known limitations

1. **Text input only.** No camera or barcode yet; a photo classifier is the obvious next step but was out of scope for an 18-day build.
2. **Three city profiles** (Seoul, Hong Kong, generic EU). Rule accuracy for other cities is not claimed; the Seoul profile is the one checked item by item against district documents.
3. **Impact factors are indicative ranges**, assembled from published life-cycle ranges; they are for communication, not certified accounting (see `docs/IMPACT_MODEL.md`).
4. **The corpus is small** (640 items, 238 of them Korean, 15 streams). Unusual items lean on the lexicon, the sourced rule file and abstention rather than on genuine generalisation.
5. **Both Seoul question sets are fixed 25 items.** The first is a coverage claim; the second was unseen during the build but did guide this iteration's rules and guards. Neither is an audit of every Korean item — the honest next test is a set written by a third party, which is why the guards cite the municipal page rather than a test file.
6. **Korean paraphrases are weaker than English ones.** A sentence that carries the object, the verb and the particle together (`이모가 만든 잼 병`) is still answered with an abstention about half the time; noun phrases are answered reliably. The paraphrase set keeps that gap visible instead of hiding it behind a keyword test.
6. **Demo persistence is local SQLite**; there is no accounts system, by design.

## 12. Roadmap

* **30 days:** photo input via an on-device classifier; five more city rule packs; rule-pack versioning so a municipality can pin and diff a release.
* **90 days:** school dashboard (class totals, contamination trends), an open rule-pack format, and a per-district collection-day and drop-off map.

## 13. License

MIT — see [`LICENSE`](LICENSE).
