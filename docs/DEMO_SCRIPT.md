# Demo video — 150 seconds, shot by shot

Target: 2:30 max (Arbiter allows 2–3 minutes). Record at 1440×900, browser zoom 110%,
one take per section, then cut. No intro animation, no logo sting.

## 0:00–0:14 — Hook (screen: the search box, empty)

> “This is a pizza box. In Seoul, a *greasy* one goes in the paid rubbish bag. A *clean*
> one goes in the paper bin. Same box, same city — the difference is a rule nobody
> remembers, and getting it wrong contaminates the whole load.”

Type into the box: `greasy pizza box`. Do **not** press Enter yet.

## 0:14–0:38 — The answer (press Enter)

Show the card appearing. Point the cursor at:

* the route headline (**General waste — volume-rate bag (종량제 봉투)**),
* the “Why this route” line with `seoul-greasy-pizza-box` and its `source_url` (Busan
  Buk-gu guidance),
* the impact block reading **0 kg diverted**.

> “Zero saved — on purpose. This box cannot be recycled; the win is that it did not go
> into the paper stream and ruin a bale. It's not a chatbot guess: every answer carries
> the rule id that produced it, and the reason it exists.”

## 0:38–0:58 — One word changes the answer (type `clean pizza box`)

Route flips to **Paper and cardboard recycling (종이류)**, rule `seoul-clean-pizza-box`,
impact **0.2 kg diverted · 0.34–0.8 kg CO₂e**.

> “One word. Different stream, different rule, and the carbon range moves with it — a
> range, not a fake decimal, because that is what the life-cycle data supports.”

## 0:58–1:15 — Same item, different city (switch profile → Hong Kong, then EU)

Hong Kong: **General waste (landfill)**. EU: **Food waste / compost**.

> “One dropdown. The model didn't change; the city's rules did. That's the part that
> makes this deployable rather than a demo toy.”

Switch back to Seoul.

## 1:15–1:35 — Uncertainty handled honestly (type `cup`, then a vague phrase)

The card shows the route plus a question: *“What is the cup made of?”* with four
buttons. Click **Glass**.

> “Ambiguous items get a question, not a guess.”

Then type `some plastic junk` → **Check your local service**.

> “A material with no object is not an answer. In recycling, a confident wrong answer is
> worse than an honest 'check'.”

## 1:35–1:55 — Batch mode (click **Use a sample list** → **Route the list**)

Table appears with **six** rows and totals.

> “A class clear-out is one paste. Six items, and the rows a teacher can print.”

Click **Reset demo** to show the counter going to zero.

## 1:55–2:15 — It works in Korean (press **한국어**, type `생선 뼈`)

The page switches language, the answer comes back **General waste — volume-rate bag
(종량제 봉투)** with the guard rule `seoul-guard-bones`.

> “The Seoul profile is in Seoul — the interface, the material names, the rules. Fish
> bones are the classic contamination: they are not food waste, and this build cannot
> answer compost confidently any more. Both 25-item Seoul sets — the one from round one
> and the unseen one — are 25 out of 25 in English and Korean.”

## 2:15–2:30 — Under the hood and close (cut to terminal)

```
$ make test
Ran 161 tests in 2.80s
OK
$ make eval-seoul
baseline  EN 25/25  KO 25/25      (fixed, round 1)
fresh     EN 25/25  KO 25/25      (unseen, round 2)
```

> “Python standard library only, 161 tests, 92% coverage, and the evaluation scripts
> exit non-zero when a floor is missed, so CI on every push can actually fail. Contamination
> is the most expensive thing in a household bin — Repath fixes the decision at the
> moment it's made, keeps the rule and its source visible, and counts what correct
> sorting is worth.”

End card (2 s): repo URL, `./run.sh`, MIT.

## Recording checklist

- [ ] Counter reset to zero before recording (`make clean` or the **Reset demo** button)
- [ ] Browser at 110% zoom, no bookmarks bar, no other tabs
- [ ] Cursor visible, no fast scrolls; each click is one deliberate action
- [ ] No secrets, no email notifications, no personal data on screen
- [ ] Captions burned in (judges often watch muted)
- [ ] Upload to YouTube (unlisted) **and** Vimeo; paste both links in the submission
