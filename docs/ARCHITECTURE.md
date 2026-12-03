# Repath — architecture and failure paths

## 1. The problem shape

Waste routing is a **classification problem wrapped in a policy problem**:

* the same physical object can be a different stream depending on where you live
  (a greasy pizza box is 종량제 general waste in Seoul, residual waste in Hong Kong, and
  bio-waste in the EU profile);
* the expensive error is not “unknown”, it is **confidently wrong** — one battery
  or one greasy box contaminates a whole load.

So the system is split so that each half can be wrong independently and be corrected:

```
                 ┌──────────────────────────────┐
  item text ───► │ 0. CONDITION                 │  good / worn / dirty / broken
  (EN or KO)     │    read from the text, and   │  or "unknown" (not assumed good)
                 │    stripped before reading   │
                 └───────────────┬──────────────┘
                                 │
                 ┌───────────────▼──────────────┐
                 │ 1. READ                      │  category + confidence
                 │    Naive Bayes over words,    │  coverage (how much of the
                 │    word bigrams, char grams,  │  text the model has ever seen)
                 │    curated lexicon (EN + KO)  │
                 └───────────────┬──────────────┘
                                 │
                 ┌───────────────▼──────────────┐
                 │ 2. ROUTE                     │  route id, steps, prep,
                 │    profile rule engine:      │  caution, "where", rule ids,
                 │    text rules → condition    │  source_url
                 │    rules → base route        │
                 └───────────────┬──────────────┘
                                 │
                 ┌───────────────▼──────────────┐
                 │ 3. REASON                    │  kg, kg diverted,
                 │    impact factors + store    │  kg CO2e point + range, trace
                 └───────────────┬──────────────┘
                                 │
                        JSON + SQLite counter
```

## 2. Why a Naive Bayes and not a hosted LLM

| Option | Why not (for this build) |
|---|---|
| Hosted LLM API | Needs a key and network; judges cannot run it offline; every answer costs money and latency |
| Fine-tuned transformer | 379 training items — a transformer would memorise, not generalise, and adds a 400 MB dependency |
| Naive Bayes + char n-grams | Trains in 0.2 s, is an 82 KB JSON file, works offline, and its mistakes are explainable |
| Rules only | Cannot handle `moth-eaten wool cardigan` without an entry for every noun |

The hybrid (NB + a curated synonym lexicon) is the compromise that keeps the demo
honest: the maths is visible, and the long tail of real product names still resolves.

### Bilingual text handling

Hangul has no spaces inside a word (`피자박스` = pizza+box), so the tokenizer keeps
`[a-z0-9가-힣]+` runs as single tokens and the character n-grams run over syllables too.
`normalize()` decomposes with NFKD to strip Latin accents, then **recomposes with NFC**
so Korean text comes back as whole syllables instead of jamo — without that step the
lexicon lookup and the n-grams silently miss every Korean word. The lexicon carries 223
Korean product names; the corpus carries 220 Korean sentences.

## 3. Decision order (and why that order)

1. **Text rules** (highest priority) — a pizza box with `greasy` must not be paper
   recycling, whatever the classifier thinks. Rules are matched on the *original* text,
   with `contains` (any), `contains_all`, `all_of_any` (groups of alternatives) and
   `contains_not`, so “pizza + grease” and “pizza − grease” are two readable rules.
2. **Condition rules** — a *broken* glass tumbler is a hazard, not a bottle-bank item;
   a *dirty* tub is not recyclable; a *working* appliance should be donated first.
   These only run when the condition is known; `unknown` is not treated as `good`.
3. **Base route** — the profile's default stream for the category.

Each step appends `{rule, note, source_url}` to the trace, which is what the UI shows
under “Why this route”. The rule id is stable and appears in tests, so a change in
policy is a change in one JSON line plus one test.

### A rule can outrank a low-confidence model, but not a vague description

The confidence floor is **0.50**. A matched profile rule is allowed to answer below it:
`wooden chopsticks` scores 0.42 because the corpus is small, but the rule that names
chopsticks is explicit and sourced, and the user deserves the answer. A rule may also
rescue a *thin coverage* score — a rule that names the item has, by definition,
recognised it (`double-coated paper cup` is three unknown tokens and one documented
exclusion). The line stays at the description itself: `some plastic junk` and
`the blue thing from the kitchen drawer` still abstain, because no rule names an object
there and guessing is exactly what the product refuses to do.

### Guards: the layer that stops a confident wrong stream

Round-2 review finding: `fish bones` and `clam shells` were answered as compost with
0.99–1.00 confidence *and* cited the Seoul page that says they are not food waste. The
cause was training labels, not the model, but relabelling alone only fixes the sentences
that were relabelled. Every Seoul profile therefore carries a `guards` list that is
evaluated **before** text rules:

```json
{"id": "seoul-guard-bones",
 "when": {"category": "food_scraps", "contains": ["bone", "뼈"]},
 "sets_category": "residual",
 "route": "general_waste",
 "note": "육류·생선의 뼈는 음식물쓰레기가 아닙니다 → 종량제 봉투…",
 "source_url": "https://news.seoul.go.kr/env/archives/564022"}
```

Guards are narrow on purpose: they match whole words where a substring would be unsafe
(`cd` must not fire inside `cd player`, `랩` must not fire inside `랩탑`), they can be
conditioned on the classifier's category (`food_scraps` for bones), and they can exclude
lookalikes (`electric toothbrush`, `toy with batteries`). A guard can also re-label the
material (`sets_category`), so the card says 종량제 rather than claiming the item is
food waste. `tests/test_rules.py::ConflictGuardTests` checks each one, its source, and
that banana peel still composts.

### Why condition is stripped before classification

`fairy lights working` was less confident than `fairy lights`: the word `working` was
an out-of-vocabulary feature that also dragged coverage down. Condition words are now
recognised as a separate axis, removed from the text handed to the classifier, and
applied afterwards — which is also what fixed `old smartphone working` (the old order
matched “old” as worn before “working” as good, so a working phone never got the
donation route).

## 4. Failure paths

| Failure | Behaviour | Where it is tested |
|---|---|---|
| Item text unknown to the model | `unknown: true`, route `check_locally`, no category claimed | `test_service.test_unknown_item_abstains` |
| Material with no object (`some plastic junk`) | abstains instead of binning the adjective | `test_service.test_vague_material_description_abstains` |
| Model is unsure between streams | route still given, but `clarify` asks a material question | `test_service.test_ambiguous_item_asks_a_clarifying_question` |
| Empty / oversized / non-string input | HTTP 400 with `bad_request`, no 500 | `test_api`, `test_service` |
| Unknown city profile | HTTP 400; never silently falls back to another city | `test_rules.test_unknown_profile_raises` |
| Invalid `condition` value | HTTP 400 | `test_service.test_bad_condition_is_rejected` |
| Malformed JSON body | HTTP 400 | `test_api.test_invalid_json_is_a_400` |
| Body larger than 64 KB | HTTP 400 before parsing | `test_api.test_oversized_body_is_rejected` |
| Path traversal on static files | 404, resolved path must stay inside `web/` | `test_api.test_traversal_is_blocked` |
| Traffic spike | per-IP token bucket, 120 req/min, 429 | `test_api.RateLimiterTests` |
| Store is empty | counter shows zeros, app still works | `test_service.StatsTests` |
| Model file missing | trains from the shipped corpus on first start | `test_classifier.test_train_from_disk_writes_a_model_file` |

Every response — JSON and static — also carries CSP (`script-src 'self'`, no inline
script or style), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`,
`X-Frame-Options: DENY` and a restrictive `Permissions-Policy`; the test suite asserts
the first three.

## 5. Data flow for one request

```
POST /api/analyze {"item": "greasy pizza box", "profile": "seoul"}
  → service.analyze()
      condition = infer_condition(text)        # "dirty" (greasy)
      core = strip_condition_words(text)       # "pizza box"
      category, confidence = model.predict(core) # cardboard, 1.0
      coverage = known_feature_mass / total    # 1.0
      rules.resolve("seoul", "cardboard", ...) # matches seoul-greasy-pizza-box
      impact.estimate("cardboard", "general_waste")
                                               # 0.2 kg → 0 diverted, 0 kg CO2e
      store.add(...)                           # demo counter
  ← 200 {route, reasoning:[seoul-greasy-pizza-box], impact, clarify:null}
```

The zero is the honest answer: a greasy box is not diverted, it is disposed of
correctly. `clean pizza box` on the same model returns `recycle_paper` and
0.2 kg diverted with a 0.34–0.80 kg CO₂e range.

## 6. Scaling notes (what would change at 10,000× the traffic)

* The classifier is stateless and reads a JSON model into memory — it scales by
  process, not by GPU.
* SQLite is per-instance; a real deployment would swap `Store` for Postgres behind
  the same three methods (`add`, `stats`, `reset`).
* City rule packs would move to versioned files with a per-municipality review step,
  because a wrong rule is worse than a missing one.
