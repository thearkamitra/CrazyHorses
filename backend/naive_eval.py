"""Single-file prototype: tag taxonomy + users + embedding-cosine scoring.

Pipeline (run this file):
  1. embed every tag (its natural-language `label`)  -> cached, computed once
  2. embed every user (name + description)
  3. cosine(user, tag) for all pairs
  4. attach top-k tags above a threshold to each user  ->  {tag_id: score}

Embedding backend (OpenAI-compatible). Set:
  PHOENIQS_API_KEY  -> api key
  PHOENIQS_API_URL  -> base url the SDK appends "/embeddings" to (usually .../v1)
  PHOENIQS_MODEL    -> embedding model / deployment name
If these are unset, falls back to a deterministic offline MOCK whose scores are
MEANINGLESS — it only proves the pipeline runs.

Design note: `id` ("category:tag") is the storage/filter key — never embed it.
`label` is the natural-language text you embed for cosine similarity.
"""

from __future__ import annotations

import hashlib
import os
import pathlib
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

import numpy as np

# Load a local .env if present (pip install python-dotenv). Python does NOT
# read .env files on its own — without this, os.getenv won't see them.
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


# =========================================================================
# Tag taxonomy
# =========================================================================
@dataclass(frozen=True)
class Tag:
    id: str       # e.g. "event:m-and-a"
    label: str    # e.g. "merger or acquisition deal"  (embed THIS)

    @property
    def category(self) -> str:
        return self.id.split(":", 1)[0]


def _t(category: str, slug: str, label: str) -> Tag:
    return Tag(id=f"{category}:{slug}", label=label)

# hereeeeeee
# =========================================================================
# VERSION 1: Original Tag Taxonomy with highly descriptive embedding labels
# =========================================================================

SECTORS = [
    _t("sector", "technology", "technology industry including software development, hardware manufacturing, and IT services"),
    _t("sector", "semiconductors", "semiconductors, microchips, and integrated circuit manufacturing"),
    _t("sector", "pharma", "pharmaceuticals, prescription drug discovery, and medicinal research"),
    _t("sector", "biotech", "biotechnology, genetic engineering, and advanced biological therapies"),
    _t("sector", "healthcare", "healthcare providers, hospitals, medical devices, and care services"),
    _t("sector", "energy", "traditional energy industry including exploration, production, and distribution"),
    _t("sector", "oil-gas", "oil and gas extraction, petroleum refining, and fossil fuel exploration"),
    _t("sector", "renewables", "renewable energy producers including solar, wind, and hydroelectric power"),
    _t("sector", "utilities", "public utilities, power supply grid operators, and water management"),
    _t("sector", "banking", "commercial banks, investment banking, and lending institutions"),
    _t("sector", "insurance", "insurance industry covering life, health, property, and casualty policies"),
    _t("sector", "consumer-staples", "consumer staples, essential household goods, and daily food or beverage products"),
    _t("sector", "consumer-discretionary", "consumer discretionary goods, luxury items, and non-essential retail"),
    _t("sector", "retail", "retail stores, supermarket chains, and digital e-commerce platforms"),
    _t("sector", "automotive", "automotive manufacturing, car makers, and vehicle parts suppliers"),
    _t("sector", "industrials", "heavy industrial manufacturing, factory equipment, and engineering services"),
    _t("sector", "aerospace-defense", "aerospace engineering, aviation manufacturing, and military defense contractors"),
    _t("sector", "mining", "mining operations, precious metals extraction, and raw material harvesting"),
    _t("sector", "real-estate", "real estate development, commercial property management, and housing construction"),
    _t("sector", "telecom", "telecommunications networks, internet service providers, and mobile carriers"),
]

ESG = [
    _t("esg", "climate-change", "climate change mitigation, global warming impact, and environmental sustainability"),
    _t("esg", "carbon-emissions", "carbon emissions tracking, greenhouse gas footprint, and net-zero targets"),
    _t("esg", "deforestation", "deforestation, forest clearing, and impact on native timber ecosystems"),
    _t("esg", "palm-oil", "sustainable palm oil sourcing and related tropical agricultural impact"),
    _t("esg", "biodiversity", "biodiversity loss, habitat destruction, and wildlife conservation efforts"),
    _t("esg", "water", "water scarcity, wastewater management, and clean water conservation"),
    _t("esg", "pollution", "industrial pollution, toxic waste disposal, and air quality degradation"),
    _t("esg", "plastic", "single-use plastic waste, ocean plastics, and packaging recycling initiatives"),
    _t("esg", "labor-rights", "labor rights, union representation, fair wages, and safe working conditions"),
    _t("esg", "human-rights", "fundamental human rights, freedom from exploitation, and ethical treatment"),
    _t("esg", "child-labor", "child labor prevention and eradication of underage exploitation in manufacturing"),
    _t("esg", "supply-chain", "ethical supply chain auditing, sustainable sourcing, and vendor transparency"),
    _t("esg", "diversity", "workplace diversity, equity, inclusion, and gender or racial representation"),
    _t("esg", "governance", "corporate governance, board independence, and transparent executive practices"),
    _t("esg", "corruption", "anti-corruption compliance, bribery prevention, and corporate ethics"),
    _t("esg", "animal-welfare", "animal welfare, cruelty-free testing, and ethical livestock treatment"),
    _t("esg", "greenwashing", "greenwashing, deceptive eco-friendly marketing, and exaggerated sustainability claims"),
    _t("esg", "sustainable-finance", "sustainable finance, green bonds, and ESG-integrated investment strategies"),
]

EVENTS = [
    _t("event", "m-and-a", "mergers, acquisitions, corporate takeovers, and business buyouts"),
    _t("event", "ipo", "initial public offering, company going public, and stock market debut"),
    _t("event", "earnings", "quarterly earnings report, financial results announcement, and revenue guidance"),
    _t("event", "dividend", "corporate dividend announcements, stock buybacks, and shareholder returns"),
    _t("event", "layoffs", "mass layoffs, workforce reduction, and major job cuts or down-sizing"),
    _t("event", "restructuring", "corporate restructuring, strategic reorganization, and spin-offs"),
    _t("event", "bankruptcy", "corporate bankruptcy filings, insolvency, and financial liquidation"),
    _t("event", "lawsuit", "corporate lawsuits, legal litigation, and major court settlements"),
    _t("event", "regulation", "new government regulations, regulatory agency actions, and compliance mandates"),
    _t("event", "antitrust", "antitrust investigations, anti-monopoly lawsuits, and market competition probes"),
    _t("event", "scandal", "corporate scandals, public controversies, and severe reputational damage"),
    _t("event", "fraud", "corporate fraud, accounting irregularities, and financial embezzlement"),
    _t("event", "data-breach", "data breaches, cyberattacks, hacking incidents, and compromised customer information"),
    _t("event", "product-launch", "major new product launches, platform releases, and market introductions"),
    _t("event", "recall", "product recalls, safety defects, and widespread manufacturing flaws"),
    _t("event", "leadership-change", "executive leadership changes, CEO resignations, and board transitions"),
]

GEO = [
    _t("geo", "switzerland", "Switzerland and the Swiss domestic market"),
    _t("geo", "germany", "Germany and the German domestic market"),
    _t("geo", "france", "France and the French domestic market"),
    _t("geo", "uk", "United Kingdom, Great Britain, and the UK domestic market"),
    _t("geo", "eu", "European Union member states and the broader European economic area"),
    _t("geo", "usa", "United States of America and the US domestic market"),
    _t("geo", "china", "Mainland China and the Chinese domestic market"),
    _t("geo", "japan", "Japan and the Japanese domestic market"),
    _t("geo", "india", "India and the Indian domestic market"),
    _t("geo", "south-america", "South American continent and Latin American regional markets"),
    _t("geo", "brazil", "Brazil and the Brazilian domestic market"),
    _t("geo", "emerging-markets", "developing and emerging market economies worldwide"),
    _t("geo", "asia-pacific", "Asia-Pacific region including Southeast Asia and Oceania"),
    _t("geo", "middle-east", "Middle East region including the Gulf states and surrounding nations"),
    _t("geo", "africa", "African continent and regional African economic markets"),
    _t("geo", "global", "global macroeconomic trends and worldwide international markets"),
]

ASSETS = [
    _t("asset", "equities", "public stocks, equities, and corporate shares traded on stock exchanges"),
    _t("asset", "bonds", "bonds, fixed income securities, and debt instruments"),
    _t("asset", "government-bonds", "sovereign government bonds, treasury bills, and state-issued debt"),
    _t("asset", "corporate-bonds", "corporate bonds, company-issued debt, and high-yield credit"),
    _t("asset", "etf", "exchange-traded funds, mutual funds, and indexed investment vehicles"),
    _t("asset", "commodities", "raw commodities, agricultural products, and bulk physical resources"),
    _t("asset", "gold", "gold bullion, silver, and precious metal assets"),
    _t("asset", "crypto", "cryptocurrencies, digital assets, and tokenized blockchain currencies"),
    _t("asset", "cash", "cash reserves, money market funds, and highly liquid short-term instruments"),
    _t("asset", "forex", "foreign exchange currency markets and international fiat trading"),
    _t("asset", "private-equity", "private equity, venture capital, and unlisted private company shares"),
    _t("asset", "hedge-fund", "hedge funds, alternative investment vehicles, and absolute return strategies"),
]

STYLES = [
    _t("style", "blue-chip", "blue chip investing focusing on large, stable, and highly established companies"),
    _t("style", "growth", "growth investing targeting companies with rapidly expanding revenues and high potential"),
    _t("style", "value", "value investing focusing on fundamentally underpriced and overlooked companies"),
    _t("style", "dividend-income", "income investing targeting reliable corporate dividends and cash flow generation"),
    _t("style", "defensive", "defensive investing prioritizing low-risk, recession-proof, and stable sectors"),
    _t("style", "aggressive", "aggressive investing accepting high risk and high volatility for maximum returns"),
    _t("style", "small-cap", "small cap investing focusing on smaller, less-established companies with room to grow"),
    _t("style", "momentum", "momentum investing following established market trends and strong price action"),
    _t("style", "capital-preservation", "capital preservation strategies focused entirely on avoiding financial loss"),
    _t("style", "low-volatility", "low volatility strategies prioritizing smooth returns and minimal price swings"),
]

THEMES = [
    _t("theme", "artificial-intelligence", "artificial intelligence, machine learning, and generative AI systems"),
    _t("theme", "automation", "industrial automation, robotics, and mechanized production lines"),
    _t("theme", "electric-vehicles", "electric vehicles, battery technology, and EV charging infrastructure"),
    _t("theme", "clean-energy", "clean energy transition, decarbonization, and next-generation power sources"),
    _t("theme", "digitalization", "corporate digital transformation, software integration, and paperless workflows"),
    _t("theme", "cybersecurity", "cybersecurity software, network defense, and digital threat protection"),
    _t("theme", "cloud", "cloud computing infrastructure, remote servers, and scalable data centers"),
    _t("theme", "aging-population", "aging population demographics, senior care, and silver economy trends"),
    _t("theme", "urbanization", "global urbanization, smart cities, and mass population shifts to urban centers"),
    _t("theme", "deglobalization", "deglobalization, supply chain reshoring, and domestic manufacturing revival"),
    _t("theme", "energy-transition", "the global macroeconomic transition from fossil fuels to sustainable energy"),
    _t("theme", "space", "commercial space economy, satellite launches, and aerospace exploration"),
    _t("theme", "quantum", "quantum computing research and advanced next-generation processing"),
    _t("theme", "blockchain", "enterprise blockchain technology, distributed ledgers, and smart contracts"),
    _t("theme", "biotech-innovation", "biotech innovation, gene editing therapies, and personalized medicine"),
    _t("theme", "circular-economy", "circular economy principles, advanced recycling, and zero-waste systems"),
]

MACRO = [
    _t("macro", "inflation", "rising inflation rates, currency devaluation, and increasing consumer prices"),
    _t("macro", "deflation", "deflationary pressures, falling asset prices, and economic contraction"),
    _t("macro", "rate-hike", "central bank interest rate hikes and tightening monetary conditions"),
    _t("macro", "rate-cut", "central bank interest rate cuts and expansive monetary easing"),
    _t("macro", "central-bank", "central bank policy decisions, monetary strategy, and quantitative easing/tightening"),
    _t("macro", "fiscal-policy", "government fiscal policy, state spending, taxation, and stimulus packages"),
    _t("macro", "recession", "economic recession, prolonged economic downturn, and shrinking GDP"),
    _t("macro", "gdp-growth", "gross domestic product growth, economic expansion, and national productivity"),
    _t("macro", "unemployment", "rising unemployment rates, job market weakness, and labor force participation"),
    _t("macro", "trade-war", "international trade wars, protective tariffs, and cross-border trade disputes"),
    _t("macro", "sanctions", "international economic sanctions, trade embargoes, and financial blacklists"),
    _t("macro", "sovereign-debt", "sovereign debt crises, national defaults, and unmanageable government borrowing"),
]

RISKS = [
    _t("risk", "reputational", "reputational risk, brand damage, and loss of public or consumer trust"),
    _t("risk", "regulatory", "regulatory risk from new laws, strict compliance rules, or government intervention"),
    _t("risk", "geopolitical", "geopolitical risk, international instability, and cross-border tensions"),
    _t("risk", "market-volatility", "extreme market volatility, unpredictable price swings, and financial instability"),
    _t("risk", "liquidity", "liquidity risk, inability to sell assets quickly, and cash flow shortages"),
    _t("risk", "credit", "credit risk, counterparty default, and downgrades to corporate debt ratings"),
    _t("risk", "concentration", "portfolio concentration risk from lack of diversification in single assets"),
    _t("risk", "operational", "operational risk, internal process failures, and supply chain breakdowns"),
    _t("risk", "climate", "climate-related financial risks, physical weather damages, and transition costs"),
    _t("risk", "cyber", "cyber risk, vulnerability to hacking, and digital infrastructure failure"),
]

VALUES = [
    _t("values", "philanthropy", "philanthropy, charitable giving, and non-profit donations"),
    _t("values", "foundation", "family foundations, private trusts, and structured charitable vehicles"),
    _t("values", "impact-investing", "impact investing designed to generate measurable social and environmental benefits"),
    _t("values", "ethical-investing", "ethical investing avoiding harmful industries and prioritizing moral alignment"),
    _t("values", "family-legacy", "family legacy planning, wealth inheritance, and multi-generational stewardship"),
    _t("values", "faith-based", "faith-based investing aligning financial decisions with specific religious principles"),
    _t("values", "community", "local community support, regional development, and grassroots economic funding"),
    _t("values", "education", "funding for educational causes, university scholarships, and academic access"),
    _t("values", "medical-research", "financial backing for medical research, disease cures, and clinical trials"),
    _t("values", "social-justice", "investing in social justice initiatives, equality, and systemic reform"),
]

TOPICS = [
    _t("topic", "politics", "domestic politics, government legislation, and political administration shifts"),
    _t("topic", "elections", "national elections, voting outcomes, and resulting political leadership changes"),
    _t("topic", "war", "war, armed conflict, military engagement, and international hostilities"),
    _t("topic", "terrorism", "terrorism, extremist attacks, and national security threats"),
    _t("topic", "pandemic", "global pandemics, widespread infectious diseases, and viral outbreaks"),
    _t("topic", "public-health", "public health policy, national healthcare infrastructure, and sanitation"),
    _t("topic", "natural-disaster", "natural disasters, earthquakes, hurricanes, and severe extreme weather events"),
    _t("topic", "climate-policy", "international climate policy, carbon treaties, and environmental agreements"),
    _t("topic", "immigration", "immigration policy, border control, and global demographic migration"),
    _t("topic", "tech-policy", "technology regulation, data privacy laws, and government tech oversight"),
    _t("topic", "science", "scientific breakthroughs, fundamental research discoveries, and new natural insights"),
    _t("topic", "space-exploration", "space exploration missions, astronomical discoveries, and extra-terrestrial research"),
    _t("topic", "sports", "major sports events, athletic leagues, and the global sports entertainment industry"),
    _t("topic", "entertainment", "entertainment industry, film, television, music, and mainstream media culture"),
    _t("topic", "energy-crisis", "energy supply crises, severe power shortages, and spiking fuel costs"),
    _t("topic", "food-security", "global food security, agricultural supply chains, and famine prevention"),
    _t("topic", "housing", "housing market dynamics, real estate affordability, and mortgage rates"),
    _t("topic", "transportation", "mass transportation networks, shipping logistics, and public transit infrastructure"),
]

TAGS: list[Tag] = SECTORS + ESG + EVENTS + GEO + ASSETS + STYLES + THEMES + MACRO + RISKS + VALUES + TOPICS

TAGS_BY_ID: dict[str, Tag] = {t.id: t for t in TAGS}

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def stock_tag(name: str) -> str:
    """Dynamic per-stock tag, e.g. 'Nestlé S.A.' -> 'stock:nestle-s-a'.
    Not part of the fixed list; embed the company name for these."""
    slug = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    slug = _SLUG_RE.sub("-", slug.strip().lower()).strip("-")
    return f"stock:{slug}"


def embedding_text(tag: Tag) -> str:
    """Text to embed for cosine similarity: the label, not the slug id.
    Prepending the category gives a small context boost."""
    return f"{tag.category}: {tag.label}"


# =========================================================================
# Users
# =========================================================================
@dataclass(frozen=True)
class User:
    name: str
    description: str


users: list[User] = [
    User(
        name="Schneider — The Personal Connection",
        description=(
            "Emotional and purpose-driven; family foundation supporting "
            "a specific chronic-illness research field"
        ),
    ),
    User(
        name="Huber — The Purpose-Driven Investor",
        description=(
            "Environmentalist financing South American reforestation; "
            "holds global consumer staples"
        ),
    ),
    User(
        name="Räber — The Defensive Value Investor",
        description=(
            "Conservative Swiss couple; precision-engineering background; "
            "averse to US tech"
        ),
    ),
    User(
        name="Ammann — The Corporate Reputation Case",
        description=(
            "Prominent Swiss entrepreneur; reputational risk equals "
            "financial risk"
        ),
    ),
    User(
        name="Giorgio - Growth driven",
        description="Has 2 children, 1 male, 1 female and is divorced. Hates shoes companies but he is unaffacted by nike, he eats Apples, but do not invest in tech."
    ),
]


# =========================================================================
# Embedding + scoring
# =========================================================================
TOP_K = 12
# Cosine from embedding models is "bunched" (mostly 0.2-0.5). With real
# embeddings raise this (~0.28-0.35) so weak/generic tags don't leak in.
MIN_SCORE = 0.0

CACHE = pathlib.Path("tag_vectors.npz")


def using_real_backend() -> bool:
    return all(
        os.getenv(k) for k in ("PHOENIQS_API_KEY", "PHOENIQS_API_URL", "PHOENIQS_MODEL")
    )


def get_embedder():
    if using_real_backend():
        from openai import OpenAI

        client = OpenAI(
            base_url=os.environ["PHOENIQS_API_URL"],
            api_key=os.environ["PHOENIQS_API_KEY"],
        )
        model = os.getenv("PHOENIQS_MODEL_EMB") or os.environ["PHOENIQS_MODEL"]

        def embed(texts: list[str]) -> list[list[float]]:
            resp = client.embeddings.create(model=model, input=texts)
            return [d.embedding for d in resp.data]

        return embed

    # offline fallback: deterministic but MEANINGLESS vectors
    def embed(texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            seed = int.from_bytes(hashlib.sha256(t.encode()).digest()[:8], "big")
            out.append(np.random.default_rng(seed).standard_normal(64).tolist())
        return out

    return embed


def embed_all(embed, texts: list[str], batch: int = 128) -> np.ndarray:
    vecs: list[list[float]] = []
    for i in range(0, len(texts), batch):
        vecs.extend(embed(texts[i : i + batch]))

    arr = np.asarray(vecs, dtype=np.float32)
    if arr.ndim != 2:
        # ragged -> some inputs returned empty/None vectors of different length
        raise ValueError(
            f"embeddings are not rectangular (shape {arr.shape}). Some inputs "
            "likely returned an empty or missing vector. Check the embedder "
            "response and that no input text is empty."
        )
    if not np.isfinite(arr).all():
        bad = int((~np.isfinite(arr)).sum())
        print(f"warning: {bad} non-finite values in embeddings -> zeroed")
        arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    return arr


def l2norm(m: np.ndarray) -> np.ndarray:
    m = np.asarray(m, dtype=np.float32)
    norms = np.clip(np.linalg.norm(m, axis=1, keepdims=True), 1e-12, None)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = m / norms
    return np.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0)


def cosine_matrix(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """(n,d) x (m,d) normalized -> (n,m) cosine. The errstate silences a
    spurious BLAS fp warning that fires on some shapes (e.g. a single row);
    the inputs/outputs here are already finite and normalized."""
    a = np.ascontiguousarray(a, dtype=np.float32)
    b = np.ascontiguousarray(b, dtype=np.float32)
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        return a @ b.T


def load_or_embed_tags(embed) -> np.ndarray:
    """Tags are fixed, so embed them once and cache to disk."""
    texts = [embedding_text(t) for t in TAGS]
    backend = os.getenv("PHOENIQS_MODEL", "mock") if using_real_backend() else "mock"
    key = hashlib.sha256(("\x00".join(texts) + "|" + backend).encode()).hexdigest()

    if CACHE.exists():
        cached = np.load(CACHE, allow_pickle=True)
        if str(cached["key"]) == key:
            return cached["vecs"]

    vecs = l2norm(embed_all(embed, texts))
    np.savez(CACHE, vecs=vecs, key=key)
    return vecs


def build_scorer():
    """Embedder + cached tag matrix, built once and reused for users and news."""
    embed = get_embedder()
    tag_vecs = load_or_embed_tags(embed)                       # (T, d)
    return embed, tag_vecs


def _top_tags(row: np.ndarray, top_k: int = TOP_K,
              min_score: float = MIN_SCORE) -> dict[str, float]:
    """Shared tail: turn a (T,) similarity row into {tag_id: score}."""
    scored: dict[str, float] = {}
    for ti in np.argsort(-row)[:top_k]:
        s = float(row[ti])
        if s < min_score:
            break
        scored[TAGS[int(ti)].id] = round(s, 4)
    return scored


def score_users(embed=None, tag_vecs=None) -> dict[str, dict[str, float]]:
    if embed is None or tag_vecs is None:
        embed, tag_vecs = build_scorer()
    user_texts = [f"{u.name}. {u.description}" for u in users]
    user_vecs = l2norm(embed_all(embed, user_texts))           # (U, d)
    sims = cosine_matrix(user_vecs, tag_vecs)                  # (U, T) cosine
    return {u.name: _top_tags(sims[ui]) for ui, u in enumerate(users)}


def chunk_text(text: str, max_chars: int = 1500, overlap: int = 200) -> list[str]:
    """Split a long text into overlapping chunks (simple char-based).
    For production prefer token-aware / sentence-aware splitting."""
    text = text.strip()
    if len(text) <= max_chars:
        return [text]
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start : start + max_chars])
        start += max_chars - overlap
    return chunks


def score_news(text: str, embed=None, tag_vecs=None,
               top_k: int = TOP_K, min_score: float = MIN_SCORE) -> dict[str, float]:
    """Score one (possibly long) news string against all tags.

    Same cosine logic as score_users, but the text is chunked and, per tag,
    we keep the BEST chunk similarity (max). This keeps a topic mentioned in a
    single paragraph from being diluted across the whole article, and avoids
    the model's input-token limit on very long strings.
    """
    if embed is None or tag_vecs is None:
        embed, tag_vecs = build_scorer()
    chunks = [c for c in chunk_text(text) if c.strip()]
    if not chunks:
        return {}
    vecs = l2norm(embed_all(embed, chunks))                    # (C, d)
    row = cosine_matrix(vecs, tag_vecs).max(axis=0)           # (T,) best chunk per tag
    return _top_tags(row, top_k, min_score)


def match_news_to_users(
    news_tags: dict[str, float],
    user_tags: dict[str, dict[str, float]],
    min_match: float = 0.0,
) -> list[tuple[str, float, list[str]]]:
    """Rank users by interest in a news.

    Interest = dot product of the two sparse tag vectors over their shared
    tags (cosine in tag space): for each common tag, news_score * user_score,
    summed. Returns (user_name, match_score, shared_tags) sorted high to low.
    """
    ranked: list[tuple[str, float, list[str]]] = []
    for name, utags in user_tags.items():
        shared = news_tags.keys() & utags.keys()
        score = sum(news_tags[t] * utags[t] for t in shared)
        if score > min_match:
            ranked.append((name, round(score, 4), sorted(shared)))
    ranked.sort(key=lambda x: -x[1])
    return ranked


if __name__ == "__main__":
    print(f"tags: {len(TAGS)}  |  ", end="")
    print("  ".join(f"{c}={n}" for c, n in Counter(t.category for t in TAGS).items()))
    print()

    embed, tag_vecs = build_scorer()           # built once, reused below
    if not using_real_backend():
        print(">> PHOENIQS_* env not set: using mock, scores below are RANDOM.\n")

    user_tags = score_users(embed, tag_vecs)
    for name, scored in user_tags.items():
        print(name)
        for tid, s in scored.items():
            print(f"  {s:+.3f}  {tid}")
        print()

    sample_news = (
        "Novo Nordisk shuts down its research division for a rare chronic "
        "disease, citing high costs and weak trial results. The decision ends "
        "a decade-long program and raises concerns among patient foundations "
        "that had partly funded the work."
    )
    print("NEWS:", sample_news[:70], "...\n")
    news_tags = score_news(sample_news, embed, tag_vecs)
    for tid, s in news_tags.items():
        print(f"  {s:+.3f}  {tid}")
    print()

    print("=== who cares about this news ===")
    for name, score, shared in match_news_to_users(news_tags, user_tags):
        via = ", ".join(t.split(":", 1)[1] for t in shared) or "(no shared tags)"
        print(f"  {score:6.3f}  {name}")
        print(f"          via {via}")
