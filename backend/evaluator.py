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


SECTORS = [
    _t("sector", "technology", "technology industry"),
    _t("sector", "semiconductors", "semiconductors and chip manufacturing"),
    _t("sector", "pharma", "pharmaceuticals"),
    _t("sector", "biotech", "biotechnology"),
    _t("sector", "healthcare", "healthcare and medical services"),
    _t("sector", "energy", "energy industry"),
    _t("sector", "oil-gas", "oil and gas"),
    _t("sector", "renewables", "renewable energy producers"),
    _t("sector", "utilities", "utilities and power supply"),
    _t("sector", "banking", "banks and lending"),
    _t("sector", "insurance", "insurance industry"),
    _t("sector", "consumer-staples", "consumer staples and household goods"),
    _t("sector", "consumer-discretionary", "consumer discretionary goods"),
    _t("sector", "retail", "retail and e-commerce"),
    _t("sector", "automotive", "automotive manufacturing"),
    _t("sector", "industrials", "industrial manufacturing and engineering"),
    _t("sector", "aerospace-defense", "aerospace and defense"),
    _t("sector", "mining", "mining and metals"),
    _t("sector", "real-estate", "real estate"),
    _t("sector", "telecom", "telecommunications"),
]

ESG = [
    _t("esg", "climate-change", "climate change"),
    _t("esg", "carbon-emissions", "carbon emissions and greenhouse gases"),
    _t("esg", "deforestation", "deforestation and forest clearing"),
    _t("esg", "palm-oil", "palm oil sourcing"),
    _t("esg", "biodiversity", "biodiversity loss"),
    _t("esg", "water", "water scarcity and management"),
    _t("esg", "pollution", "pollution and waste"),
    _t("esg", "plastic", "plastic waste"),
    _t("esg", "labor-rights", "labor rights and fair working conditions"),
    _t("esg", "human-rights", "human rights"),
    _t("esg", "child-labor", "child labor"),
    _t("esg", "supply-chain", "ethical and sustainable supply chain"),
    _t("esg", "diversity", "diversity and inclusion"),
    _t("esg", "governance", "corporate governance"),
    _t("esg", "corruption", "corruption and bribery"),
    _t("esg", "animal-welfare", "animal welfare"),
    _t("esg", "greenwashing", "greenwashing"),
    _t("esg", "sustainable-finance", "sustainable and green finance"),
]

EVENTS = [
    _t("event", "m-and-a", "merger or acquisition deal"),
    _t("event", "ipo", "initial public offering"),
    _t("event", "earnings", "quarterly earnings report"),
    _t("event", "dividend", "dividend announcement"),
    _t("event", "layoffs", "layoffs and job cuts"),
    _t("event", "restructuring", "corporate restructuring"),
    _t("event", "bankruptcy", "bankruptcy or insolvency"),
    _t("event", "lawsuit", "lawsuit or litigation"),
    _t("event", "regulation", "new regulation or regulatory action"),
    _t("event", "antitrust", "antitrust investigation"),
    _t("event", "scandal", "corporate scandal or controversy"),
    _t("event", "fraud", "fraud or accounting irregularities"),
    _t("event", "data-breach", "data breach or cyber incident"),
    _t("event", "product-launch", "new product launch"),
    _t("event", "recall", "product recall"),
    _t("event", "leadership-change", "executive or leadership change"),
]

GEO = [
    _t("geo", "switzerland", "Switzerland"),
    _t("geo", "germany", "Germany"),
    _t("geo", "france", "France"),
    _t("geo", "uk", "United Kingdom"),
    _t("geo", "eu", "European Union"),
    _t("geo", "usa", "United States"),
    _t("geo", "china", "China"),
    _t("geo", "japan", "Japan"),
    _t("geo", "india", "India"),
    _t("geo", "south-america", "South America"),
    _t("geo", "brazil", "Brazil"),
    _t("geo", "emerging-markets", "emerging markets"),
    _t("geo", "asia-pacific", "Asia-Pacific region"),
    _t("geo", "middle-east", "Middle East"),
    _t("geo", "africa", "Africa"),
    _t("geo", "global", "global and worldwide"),
]

ASSETS = [
    _t("asset", "equities", "stocks and equities"),
    _t("asset", "bonds", "bonds and fixed income"),
    _t("asset", "government-bonds", "government bonds"),
    _t("asset", "corporate-bonds", "corporate bonds"),
    _t("asset", "etf", "exchange-traded funds"),
    _t("asset", "commodities", "commodities"),
    _t("asset", "gold", "gold and precious metals"),
    _t("asset", "crypto", "cryptocurrency"),
    _t("asset", "cash", "cash and money market"),
    _t("asset", "forex", "foreign exchange currencies"),
    _t("asset", "private-equity", "private equity"),
    _t("asset", "hedge-fund", "hedge funds"),
]

STYLES = [
    _t("style", "blue-chip", "blue chip large established companies"),
    _t("style", "growth", "growth investing"),
    _t("style", "value", "value investing"),
    _t("style", "dividend-income", "dividend income investing"),
    _t("style", "defensive", "defensive low-risk investing"),
    _t("style", "aggressive", "aggressive high-risk investing"),
    _t("style", "small-cap", "small cap companies"),
    _t("style", "momentum", "momentum investing"),
    _t("style", "capital-preservation", "capital preservation"),
    _t("style", "low-volatility", "low volatility"),
]

THEMES = [
    _t("theme", "artificial-intelligence", "artificial intelligence"),
    _t("theme", "automation", "automation and robotics"),
    _t("theme", "electric-vehicles", "electric vehicles"),
    _t("theme", "clean-energy", "clean energy"),
    _t("theme", "digitalization", "digital transformation"),
    _t("theme", "cybersecurity", "cybersecurity"),
    _t("theme", "cloud", "cloud computing"),
    _t("theme", "aging-population", "aging population demographics"),
    _t("theme", "urbanization", "urbanization"),
    _t("theme", "deglobalization", "deglobalization and reshoring"),
    _t("theme", "energy-transition", "energy transition"),
    _t("theme", "space", "space economy"),
    _t("theme", "quantum", "quantum computing"),
    _t("theme", "blockchain", "blockchain technology"),
    _t("theme", "biotech-innovation", "biotech innovation and gene therapy"),
    _t("theme", "circular-economy", "circular economy and recycling"),
]

MACRO = [
    _t("macro", "inflation", "inflation"),
    _t("macro", "deflation", "deflation"),
    _t("macro", "rate-hike", "interest rate hike"),
    _t("macro", "rate-cut", "interest rate cut"),
    _t("macro", "central-bank", "central bank monetary policy"),
    _t("macro", "fiscal-policy", "government fiscal policy"),
    _t("macro", "recession", "economic recession"),
    _t("macro", "gdp-growth", "GDP growth"),
    _t("macro", "unemployment", "unemployment"),
    _t("macro", "trade-war", "trade war and tariffs"),
    _t("macro", "sanctions", "economic sanctions"),
    _t("macro", "sovereign-debt", "sovereign debt crisis"),
]

RISKS = [
    _t("risk", "reputational", "reputational risk"),
    _t("risk", "regulatory", "regulatory risk"),
    _t("risk", "geopolitical", "geopolitical risk"),
    _t("risk", "market-volatility", "market volatility"),
    _t("risk", "liquidity", "liquidity risk"),
    _t("risk", "credit", "credit risk"),
    _t("risk", "concentration", "portfolio concentration risk"),
    _t("risk", "operational", "operational risk"),
    _t("risk", "climate", "climate-related financial risk"),
    _t("risk", "cyber", "cyber risk"),
]

VALUES = [
    _t("values", "philanthropy", "philanthropy and charitable giving"),
    _t("values", "foundation", "family foundation"),
    _t("values", "impact-investing", "impact investing"),
    _t("values", "ethical-investing", "ethical and socially responsible investing"),
    _t("values", "family-legacy", "family legacy and inheritance"),
    _t("values", "faith-based", "faith-based investing"),
    _t("values", "community", "local community support"),
    _t("values", "education", "education causes"),
    _t("values", "medical-research", "medical and disease research funding"),
    _t("values", "social-justice", "social justice"),
]

TOPICS = [
    _t("topic", "politics", "politics and government"),
    _t("topic", "elections", "elections"),
    _t("topic", "war", "war and armed conflict"),
    _t("topic", "terrorism", "terrorism"),
    _t("topic", "pandemic", "pandemic and infectious disease"),
    _t("topic", "public-health", "public health"),
    _t("topic", "natural-disaster", "natural disasters"),
    _t("topic", "climate-policy", "climate policy and agreements"),
    _t("topic", "immigration", "immigration"),
    _t("topic", "tech-policy", "technology regulation and policy"),
    _t("topic", "science", "scientific breakthroughs"),
    _t("topic", "space-exploration", "space exploration"),
    _t("topic", "sports", "sports"),
    _t("topic", "entertainment", "entertainment and media"),
    _t("topic", "energy-crisis", "energy crisis"),
    _t("topic", "food-security", "food security"),
    _t("topic", "housing", "housing market"),
    _t("topic", "transportation", "transportation and logistics"),
]

TAGS: list[Tag] = (
    SECTORS + ESG + EVENTS + GEO + ASSETS + STYLES
    + THEMES + MACRO + RISKS + VALUES + TOPICS
)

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
            "a specific chronic-illness research field, trigger: Pharma company shuts down its research division for that disease"
        ),
    ),
    User(
        name="Huber — The Purpose-Driven Investor",
        description=(
            "Environmentalist financing South American reforestation; "
            "holds global consumer staples, trigger: Consumer goods company announces historic palm oil deforestation cut-off"
        ),
    ),
    User(
        name="Räber — The Defensive Value Investor",
        description=(
            "Conservative Swiss couple; precision-engineering background; "
            "averse to US tech, trigger: CIO suggests rebalancing from blue chips into US AI stocks"
        ),
    ),
    User(
        name="Ammann — The Corporate Reputation Case",
        description=(
            "Prominent Swiss entrepreneur; reputational risk equals "
            "financial risk, trigger: Labour exploitation scandal hits a consumer brand in the portfolio"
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
        model = os.environ["PHOENIQS_MODEL_EMB"]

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
        "Pharma company shuts down its research division for a rare chronic "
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
