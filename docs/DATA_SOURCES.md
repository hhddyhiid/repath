# Where the city rules come from (and how far to trust them)

Repath ships three profiles. Every text rule and every condition rule in
[`data/rules.json`](../data/rules.json) now carries its own `source_url`, and the API
returns it inside the rule trace, so a reviewer can follow any single answer back to the
document it came from instead of trusting a blanket disclaimer.

## Source documents

| Key | Document | Used for |
|---|---|---|
| Seoul 2025 표준 배출기준 | <https://news.seoul.go.kr/env/archives/564022> | Seoul item-level streams and the 재활용 비해당 품목 table: 종이팩 전용수거함, 깨진 유리, 폐형광등, 옷걸이, 나무젓가락, 랩, 스티로폼, 종이컵, 영수증, 알루미늄 호일, 완구, 칫솔, CD·DVD, 부탄가스, 우산, 솜이불 |
| 부산광역시 북구 분리배출 품목 길잡이 | <https://www.bsbukgu.go.kr/index.bsbukgu?menuCd=DOM_000000103005001001> | Pizza box: 종이류 when clean, 종량제 when oiled (the flagship rule) |
| 인천 미추홀구 재활용품 분리배출 요령 | <https://www.michuhol.go.kr/downloads/living/분리배출요령.pdf> | Second confirmation of the same pizza-box rule |
| 강서구 음식물쓰레기 분리배출 요령 | <https://www.gangseo.seoul.kr/env/env010201> | What is *not* food waste: eggshells, bones, shells |
| Hong Kong Waste Reduction Website (EPD) | <https://www.wastereduction.gov.hk/en> | GREEN@COMMUNITY, glass bottle points, WEEE·PARK assumptions |
| EU Waste Framework Directive | <https://environment.ec.europa.eu/topics/waste-and-recycling/waste-framework-directive_en> | Separate collection obligations behind the generic EU profile |

## Seoul, KR

| Rule | What it asserts | Source |
|---|---|---|
| `seoul-greasy-pizza-box` | Oiled/food-soaked pizza box → 종량제 bag. **Not** food waste, **not** 종이류 | Busan Buk-gu, Incheon Michuhol-gu |
| `seoul-clean-pizza-box` | Clean pizza box → 종이류 (paper) | Busan Buk-gu |
| `seoul-milk-carton` | Drink cartons → 종이팩 전용 수거함 | Seoul 2025 |
| `seoul-soju-bottle` | 소주·맥주 bottles carry 공병 보증금 → deposit return | Seoul 2025 |
| `seoul-styrofoam-clean` / `-dirty` | Clean foam is 분리배출; food-stained foam is 종량제 | Seoul 2025 |
| `seoul-fluorescent` | Fluorescent tubes → 폐형광등 수거함 | Seoul 2025 |
| `seoul-medicine` | 폐의약품 → 약국/보건소 | Seoul 2025 |
| `seoul-thermal-receipt` | 감열지 receipts → 종량제 | Seoul 2025 |
| `seoul-ceramic` | 도자기·사기 → 종량제 | Seoul 2025 |
| `seoul-chopsticks`, `seoul-paper-cup` | 나무젓가락, 코팅 종이컵 → 종량제 | Seoul 2025 |
| `seoul-paper-coating` | 비닐코팅 종이, 택배전표, 사진용지, 종이호일, 화장지 → 종량제 | Seoul 2025 |
| `seoul-insulated-box` | 보냉 택배 상자 (알루미늄박·비닐 안감) → 종량제 | Seoul 2025 |
| `seoul-big-plastic` | 낚싯대·유모차·캐리어·골프가방 → 대형폐기물 | Seoul 2025 |
| `seoul-umbrella`, `seoul-flooring` | 우산, 장판·돗자리·천막 → 대형폐기물 | Seoul 2025 |
| `seoul-cotton-bedding` | 솜이불·쿠션 → 대형폐기물 | Seoul 2025 |
| `seoul-glass-coated` | 크리스탈·판유리·내열유리·조명기구 유리 → 종량제(소량)/특수규격마대 | Seoul 2025 |
| `seoul-pressurised-can` | 내용물 남은 부탄가스·락카·스프레이 → 특수규격마대 | Seoul 2025 |
| `seoul-fruit-net`, `seoul-film-not-recyclable` | 과일망, 랩필름, 식탁보, 고무호스, 노끈, 현수막 → 종량제 | Seoul 2025 |
| `seoul-styrofoam-construction` | 건축용 스티로폼 → 대형폐기물 | Seoul 2025 |
| `seoul-padded-envelope` | 에어캡 완충 봉투 → 종량제 | Seoul 2025 |
| `seoul-bubble-wrap`, `seoul-film-bag` | 뽁뽁이, 비닐봉지, 과자 봉지 → 비닐류 | Seoul 2025 |
| `seoul-bedding` | 이불·담요 → 종량제 (or 대형폐기물 if bulky) | Seoul 2025 |
| `seoul-textile-like-new` | Wearable clothing → 의류 수거함 / donation | Seoul 2025 |
| `seoul-glass-broken` | 깨진 유리 → 신문지에 싸서 종량제 | Seoul 2025 |
| `seoul-electronics-working` | Working appliance → reuse before shredding | Seoul 2025 general principle |

### Conflict guards (evaluated before every text rule)

| Guard | What it blocks | Source |
|---|---|---|
| `seoul-guard-bones` | 육류·생선 뼈 → 종량제 (never compost) | Seoul 2025 |
| `seoul-guard-shells` | 어패류 껍데기, 달걀 껍질 → 종량제 | Seoul 2025 / Gangseo-gu |
| `seoul-guard-peels` | 양파·마늘·감귤·오렌지 껍질, 채소 뿌리, 딱딱한 과일 껍데기 → 종량제 | Seoul 2025 / Gangseo-gu |
| `seoul-guard-tea-bags`, `-fruit-stones` | 티백, 핵과 씨 → 종량제 | Seoul 2025 |
| `seoul-guard-toys`, `-hangers`, `-cd`, `-toothbrush` | 완구, 옷걸이, CD·DVD, 칫솔 → 종량제 | Seoul 2025 |
| `seoul-guard-foil`, `-cling-film` | 알루미늄 호일, 랩 → 종량제 | Seoul 2025 |
| `seoul-guard-rubber-gloves`, `-led-bulb` | 고무장갑, 깨진 LED 조명 → 종량제 | Seoul 2025 |

Base routes (volume-rate bags for general waste, mandatory food separation, 주민센터 for
batteries) are attributed to the profile-level `source_url` (Seoul 2025) rather than to a
single rule.

## Hong Kong, HK

| Assumption | Basis |
|---|---|
| Glass bottles go to a glass bottle collection point | Glass bottle collection scheme (GREEN@COMMUNITY / estates) |
| E-waste goes to WEEE·PARK or a GREEN@COMMUNITY station | WEEE·PARK producer responsibility scheme |
| Bulky items are booked through FEHD | Standard FEHD bulky item removal |
| Soft plastic and foam are not collected curbside | No territory-wide kerbside soft-plastic collection |
| Food waste bins exist only in some estates | Pilot/estate-specific collection |
| Greasy board → general waste | Local paper mills reject oiled fibre |

## Generic EU municipality

| Assumption | Basis |
|---|---|
| Paper/card, glass, packaging (plastic + metal), bio-waste are separate streams | EU separate-collection obligation |
| Packaging must be empty and rinsed | Standard acceptance criterion |
| Soft plastic goes to a supermarket drop-off | Common but not universal |
| Bulky waste is booked with the municipality | Common (Recyclinghof / déchèterie) |
| Greasy board → bio-waste *where the municipality accepts it* | National practice varies; the rule note says so |

## What is *not* claimed

- No specific district's ordinance PDF is reproduced; the links above are the guidance
  pages the rules were checked against.
- No collection day, fee amount, sticker price or fine is asserted. `where` names the
  kind of point (주민센터, 재활용 정거장, 의류 수거함), not a specific address.
- The Hong Kong and EU profiles are *skeletons* with a programme-level source, not
  item-by-item citations like Seoul. The Seoul profile is the one that was checked
  line by line, and it is the one with two 25-item bilingual regression sets
  (`seoul_baseline.jsonl`, and the unseen `seoul_fresh.jsonl`).
- The training corpus and the lexicon were corrected in this iteration: 16 labels that
  contradicted the Seoul table (bone/shell/foil/toy/hanger/cling-film/eggshell/tea-bag →
  food scraps or recyclable material) were relabelled `residual`, and drink cartons are
  `paper` that Seoul routes to the 종이팩 bank. Thirteen lexicon entries were corrected the same way
  (`bones`, `shells`, `teabag`, `foil`, `toy`, `hanger`, `옷걸이`, `랩`, `젓가락`,
  `나무젓가락`, `베개` → `residual`; `우유팩`, `종이팩` → `paper`).
- Ten round-1 corpus rows were removed because their exact wording also appears in the
  unseen Seoul set (`newspaper`, `beer bottle`, `shampoo bottle`, `fish bones`,
  `aluminum foil`, `plastic toy`, `신문지`, `맥주병`, `택배 상자`, `과자 봉지`), so the
  second set really is unseen.
- If a district differs, the rule id makes it a one-line change — and the test suite
  tells you which behaviour you changed.

## How to add or correct a city

1. Copy a profile block in `data/rules.json`.
2. Fill `base_route` for all 14 categories (a test fails if any is missing).
3. Add `text_rules` / `condition_rules` with an `id`, a `note` and a `source_url`
   (a test fails if the URL is missing).
4. Add `route_labels` / `where` strings with the local names (재활용 정거장, 종량제 봉투).
5. Add items to `data/seoul_baseline.jsonl`-style sets if you have an official list, then
   run `make test` and `make eval-seoul`.
