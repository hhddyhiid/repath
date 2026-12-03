# Impact model — where the numbers come from, and where they stop

Repath shows four numbers per item: **kg**, **kg diverted**, **kg CO₂e** and the
**CO₂e range**. This page exists so nobody — judge, teacher or journalist — mistakes
them for audited carbon accounting.

## 1. How the numbers are produced

```
kg              : user-provided mass, otherwise a per-category default mass
kg diverted     : kg, unless the route is general_waste or check_locally (then 0)
kg CO₂e         : kg diverted × category factor × reuse multiplier (1.2 for
                  repair / donate routes)
kg CO₂e range   : the same, using the low and high factor of the category
```

Everything lives in [`data/impact.json`](../data/impact.json); there is no hidden
calculation. Every response carries `factor_kg_co2e_per_kg`, `factor_range`,
`factor_source_url` and `basis`, so a reviewer can recompute the value by hand.

## 2. The factor table (with ranges)

| Stream | CO₂e per kg diverted (low · mid · high) | Default mass | Basis in one line |
|---|---|---|---|
| Metal | 6.0 · **8.5** · 12.0 | 0.03 kg | Aluminium/steel recycling displaces virgin smelting |
| E-waste | 3.0 · **5.0** · 7.0 | 0.35 kg | Precious and critical metal recovery |
| Batteries | 2.5 · **4.5** · 7.0 | 0.025 kg | Avoided mining plus avoided heavy-metal contamination |
| Paper | 2.0 · **3.4** · 5.0 | 0.10 kg | Avoided pulping and landfill methane |
| Cardboard | 1.7 · **3.1** · 4.0 | **0.20 kg** | Recycled fibre displaces virgin kraft |
| Bulky (reuse) | 1.5 · **3.0** · 5.0 | 12 kg | Whole new product avoided |
| Textile | 1.2 · **2.3** · 4.0 | 0.5 kg | Reuse avoids fibre production |
| Rigid plastic | 1.0 · **1.9** · 3.0 | 0.05 kg | Recycled PET/HDPE displaces virgin polymer |
| Hazardous | 0.5 · **1.5** · 3.0 | 0.5 kg | Mainly avoided contamination of other streams |
| Soft plastic | 0.4 · **1.0** · 2.0 | 0.02 kg | Low-value stream; avoids jammed sorting lines |
| Mixed/composite | 0.3 · **0.7** · 1.5 | 0.04 kg | Mostly avoided contamination |
| Residual (종량제) | 0 · **0** · 0 | 0.05 kg | Not recyclable by design; the credit is zero and the mass is still counted |
| Glass | 0.3 · **0.6** · 1.2 | 0.4 kg | Cullet lowers furnace temperature |
| Food scraps | 0.3 · **0.55** · 1.0 | 0.25 kg | Avoided methane from anaerobic decay |
| Yard waste | 0.2 · **0.45** · 0.8 | 2.0 kg | Composting returns carbon to soil |

### Why the default masses changed

The previous build used **0.55 kg for cardboard**, so a single pizza box reported
1.705 kg CO₂e. A flattened pizza box is 0.12–0.30 kg; the default is now 0.20 kg and
each category carries a `kg_range`. Bulky dropped from 18 kg to 12 kg for the same
reason — a default mass should describe the item a household actually carries, not the
heaviest possible instance.

## 3. Where the ranges come from

The mid values are order-of-magnitude figures assembled from published life-cycle
ranges for municipal waste (EPA WARM-style material factors and national conversion
factor sets). Each category in `data/impact.json` carries:

* `source_url` — where the factor family comes from
  (EPA WARM: <https://www.epa.gov/warm>; UK conversion factors:
  <https://www.gov.uk/government/collections/government-conversion-factors-for-company-reporting>);
* `source_note` — what pushes a value to the low or the high end;
* `co2e_low` / `co2e_high` — the range shown in the UI.

Two entries deserve an explicit warning:

* **Batteries** — chemistry varies by a factor of three (alkaline vs lithium-ion), so the
  factor is an engineering estimate, not a table lookup.
* **Hazardous** — the "saving" is mostly avoided contamination of other streams, which is
  real but not a per-kg emissions factor at all. It is the weakest number in the table
  and the `source_note` says so.

Why ranges at all:

* the true value depends on the local grid, transport distance and the recycling
  facility's efficiency;
* reuse savings depend on what the item replaces, which is unknowable from a text box;
* contamination changes everything — a bale rejected at the plant has a *negative*
  recycling value.

Repath therefore never claims a specific avoided-emissions figure for a specific
municipality. It claims: *in the right stream, this item is worth recovering; here is
a defensible order of magnitude, and here is the span it sits in.*

## 4. What would make it real

1. Municipality-specific factors (grid intensity, haul distance, facility mix).
2. Weigh-scale data instead of default masses (a school's actual kg per week).
3. Outcome tracking: was the item actually collected in the stream it was routed to?
   Without that, “diverted” is an intent metric, not an outcome metric.

Until (3), the counter should be read as **“what correct sorting is worth”**, and the
UI says exactly that.

## 5. Why this matters for the theme

The theme track asks for a project whose *primary purpose* is waste reduction, sorting
or recycling, plus a way to measure whether it worked. The measurement plan is:

* **Primary metric:** contamination rate of the streams a school puts out
  (share of wrongly sorted items found in an audit of 100 items).
* **Secondary:** kg routed away from general waste per participating household.
* **Guardrail:** abstention rate — if the system starts guessing instead of asking, the
  contamination metric will get worse even while “items routed” goes up.

That guardrail is why the classifier is allowed to say “I don't know”.
