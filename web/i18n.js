// Repath UI strings — English and Korean.
// The Seoul profile is the one that has to feel native, so the Korean column is not a
// literal translation of the English: it uses the words a Seoul household reads on a
// 분리배출 notice (종량제 봉투, 재활용 정거장, 대형폐기물 스티커).
const REPATH_I18N = {
  en: {
    tagline: "every item gets a second route",
    cityProfile: "City profile",
    demoBadge: "demo data",
    demoTitle: "Scan history is demo data and resets from the button below",
    skip: "Skip to content",
    heroTitle: "Where should this go?",
    heroLede:
      "Type what you're holding. Repath reads the material, checks the rules for your city, and tells you the one route that keeps it out of landfill — with the reason.",
    itemLabel: "Item description",
    placeholder: "e.g. greasy pizza box",
    routeButton: "Route it",
    moreDetail: "More detail (optional)",
    conditionLabel: "Condition",
    conditionAuto: "Let Repath decide",
    conditionGood: "Working / like new",
    conditionWorn: "Worn or stained",
    conditionDirty: "Dirty or greasy",
    conditionBroken: "Broken",
    massLabel: "Weight in kg",
    massPlaceholder: "estimate",
    batchTitle: "Route a whole bag",
    batchLede: "Paste a shopping list or a clear-out list, one item per line (up to 25).",
    batchLabel: "Items, one per line",
    batchPlaceholder: "dead AA batteries\ngreasy pizza box\ntorn t-shirt\nempty shampoo bottle",
    batchRun: "Route the list",
    batchFill: "Use a sample list",
    statItems: "items routed",
    statDiverted: "kept out of landfill",
    statCo2: "CO₂e avoided (est.)",
    reset: "Reset demo",
    resetNote: "clears the counter above",
    howTitle: "How it decides",
    how1: "<strong>Read the item.</strong> A Naive Bayes model over words and character n-grams picks one of 15 material streams, and says how sure it is.",
    how2: "<strong>Apply your city's rules.</strong> A data-driven rule engine overrides the model where local practice differs — food waste, glass banks, greasy board, bulky stickers.",
    how3: "<strong>Admit uncertainty.</strong> Outside its vocabulary it returns “check locally” instead of guessing, and asks a clarifying question when the material is genuinely ambiguous.",
    how4: "<strong>Count the consequence.</strong> Each route carries an indicative CO₂e factor, so the demo counter shows what correct sorting is worth.",
    fineprint: "Estimates are indicative, not a certified carbon calculation. See docs/IMPACT_MODEL.md in the repo.",
    footer: "Repath 1.1 · open source (MIT)",
    language: "한국어",
    loading: "Reading the item and checking rules…",
    notRecognised: "not recognised",
    lowConfidence: "low confidence",
    conditionPrefix: "condition",
    notStated: "not stated",
    match: "match",
    whyThisRoute: "Why this route",
    whatItSaves: "What it saves",
    modelAlso: "Model also considered",
    oneQuestion: "One question:",
    item: "item",
    diverted: "diverted",
    co2e: "CO₂e",
    tableItem: "Item",
    tableMaterial: "Material",
    tableRoute: "Route",
    tableDiverted: "Diverted",
    tableCo2: "CO₂e",
    batchItems: "items",
    batchDiverted: "diverted",
    batchCo2: "CO₂e avoided",
    prep: "Prep:",
    where: "Where",
    clarifyHint: "Pick the closest one:",
  },
  ko: {
    tagline: "모든 물건에 두 번째 길을",
    cityProfile: "지역 기준",
    demoBadge: "데모 데이터",
    demoTitle: "스캔 기록은 데모용이며 아래 버튼으로 초기화됩니다",
    skip: "본문으로 건너뛰기",
    heroTitle: "이거 어디에 버려야 할까요?",
    heroLede:
      "지금 들고 있는 물건을 적어 주세요. Repath가 재질을 읽고, 우리 동네 분리배출 기준을 확인해서, 매립으로 가지 않는 한 가지 배출 방법과 그 이유를 알려 드립니다.",
    itemLabel: "물건 설명",
    placeholder: "예: 기름 묻은 피자박스",
    routeButton: "배출 방법 확인",
    moreDetail: "자세히 입력 (선택)",
    conditionLabel: "상태",
    conditionAuto: "Repath가 판단",
    conditionGood: "사용 가능 / 새것 같은",
    conditionWorn: "낡거나 얼룩",
    conditionDirty: "오염되거나 기름때",
    conditionBroken: "고장·파손",
    massLabel: "무게(kg)",
    massPlaceholder: "대략",
    batchTitle: "한 봉지에 담아 확인",
    batchLede: "정리 목록을 한 줄에 하나씩 붙여 넣으세요 (최대 25개).",
    batchLabel: "물건 목록, 한 줄에 하나",
    batchPlaceholder: "폐건전지\n기름 묻은 피자박스\n낡은 티셔츠\n빈 샴푸통",
    batchRun: "목록 확인",
    batchFill: "예시 목록 채우기",
    statItems: "확인한 물건",
    statDiverted: "매립에서 지킨 무게",
    statCo2: "줄인 CO₂e (추정)",
    reset: "데모 초기화",
    resetNote: "위 숫자를 지웁니다",
    howTitle: "판단하는 방법",
    how1:
      "<strong>물건을 읽습니다.</strong> 단어와 글자 n-그램으로 학습한 나이브 베이즈 모델이 15개 재질 중 하나를 고르고, 얼마나 확신하는지 밝힙니다.",
    how2:
      "<strong>지역 기준을 적용합니다.</strong> 규칙 엔진이 지자체 기준이 다른 부분(음식물쓰레기, 유리병, 오염된 종이, 대형폐기물 스티커)을 모델 위에 덮어씁니다.",
    how3:
      "<strong>모르면 인정합니다.</strong> 어휘 밖의 물건은 추측하지 않고 ‘동네 기준 확인’을 돌려주며, 재질이 애매하면 한 가지 질문을 드립니다.",
    how4:
      "<strong>결과를 숫자로 셉니다.</strong> 배출 경로마다 개략적인 CO₂e 계수를 붙여, 올바른 분리의 가치를 보여 줍니다.",
    fineprint: "수치는 개략적인 추정이며 인증된 탄소 계산이 아닙니다. 저장소의 docs/IMPACT_MODEL.md를 보세요.",
    footer: "Repath 1.1 · 오픈소스 (MIT)",
    language: "English",
    loading: "물건을 읽고 기준을 확인하는 중…",
    notRecognised: "인식하지 못함",
    lowConfidence: "확신 낮음",
    conditionPrefix: "상태",
    notStated: "입력 없음",
    match: "일치",
    whyThisRoute: "이 경로인 이유",
    whatItSaves: "줄어드는 양",
    modelAlso: "모델이 함께 고려한 재질",
    oneQuestion: "한 가지만 여쭤볼게요:",
    item: "물건",
    diverted: "재활용",
    co2e: "CO₂e",
    tableItem: "물건",
    tableMaterial: "재질",
    tableRoute: "배출 방법",
    tableDiverted: "재활용",
    tableCo2: "CO₂e",
    batchItems: "개",
    batchDiverted: "재활용",
    batchCo2: "줄인 CO₂e",
    prep: "준비:",
    where: "배출 장소",
    clarifyHint: "가까운 것을 골라 주세요:",
  },
};

// Korean names for the material streams, so the card reads as Korean when the Seoul
// profile is used in Korean.
const REPATH_CATEGORY_KO = {
  battery: "폐건전지",
  e_waste: "폐가전·소형 전자제품",
  textile: "의류·원단",
  glass: "유리병",
  paper: "종이류",
  cardboard: "골판지류",
  plastic_rigid: "플라스틱 용기",
  plastic_film: "비닐류",
  food_scraps: "음식물쓰레기",
  yard_waste: "정원·가지 쓰레기",
  hazardous: "유해폐기물",
  bulky: "대형폐기물",
  composite: "혼합재질",
  metal: "금속캔",
  residual: "종량제 봉투",
};

const REPATH_LANGS = ["en", "ko"];

function repathLang() {
  return document.documentElement.dataset.lang === "ko" ? "ko" : "en";
}

function t(key) {
  const table = REPATH_I18N[repathLang()] || REPATH_I18N.en;
  return table[key] ?? REPATH_I18N.en[key] ?? key;
}

function categoryLabel(id, fallback) {
  if (repathLang() === "ko" && REPATH_CATEGORY_KO[id]) return REPATH_CATEGORY_KO[id];
  return fallback;
}

function repathApplyLanguage(lang) {
  const next = REPATH_LANGS.includes(lang) ? lang : "en";
  document.documentElement.dataset.lang = next;
  document.documentElement.lang = next;
  for (const node of document.querySelectorAll("[data-i18n]")) {
    node.innerHTML = t(node.dataset.i18n);
  }
  for (const node of document.querySelectorAll("[data-i18n-placeholder]")) {
    node.placeholder = t(node.dataset.i18nPlaceholder);
  }
  for (const node of document.querySelectorAll("[data-i18n-aria]")) {
    node.setAttribute("aria-label", t(node.dataset.i18nAria));
  }
  const toggle = document.querySelector("#language");
  if (toggle) {
    toggle.textContent = t("language");
    toggle.setAttribute("lang", next === "ko" ? "en" : "ko");
  }
  try {
    localStorage.setItem("repath-lang", next);
  } catch (error) {
    /* private mode: the choice just does not persist */
  }
  document.dispatchEvent(new CustomEvent("repath:language", { detail: next }));
}

function repathInitialLanguage() {
  try {
    const saved = localStorage.getItem("repath-lang");
    if (REPATH_LANGS.includes(saved)) return saved;
  } catch (error) {
    /* ignore */
  }
  const browser = (navigator.language || "en").toLowerCase();
  return browser.startsWith("ko") ? "ko" : "en";
}
