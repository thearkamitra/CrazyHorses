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
# VERSION 3: Simplified/Consolidated Tag Taxonomy with very broad embedding labels
# =========================================================================

SECTORS = [
    _t("sector", "tech-and-comms", "technology, software, hardware, semiconductors, and telecommunications networks"),
    _t("sector", "healthcare-life-sciences", "healthcare services, pharmaceutical research, biotech, and medical devices"),
    _t("sector", "energy-and-utilities", "oil, gas, renewable energy producers, and public water or power utilities"),
    _t("sector", "financials", "banking, insurance, investment services, and financial lending institutions"),
    _t("sector", "consumer-goods", "retail, e-commerce, household staples, and luxury discretionary items"),
    _t("sector", "industrials-manufacturing", "heavy manufacturing, engineering, aerospace, defense, and automotive"),
    _t("sector", "real-estate-materials", "real estate property, mining, metals, and raw material extraction"),
]

ESG = [
    _t("esg", "environmental", "environmental factors including climate change, carbon emissions, deforestation, pollution, and water scarcity"),
    _t("esg", "social", "social factors including human rights, labor conditions, diversity, inclusion, and supply chain ethics"),
    _t("esg", "governance", "corporate governance including board independence, executive pay fairness, anti-corruption, and transparency"),
]

EVENTS = [
    _t("event", "corporate-action", "mergers, acquisitions, IPOs, restructuring, spin-offs, and bankruptcy filings"),
    _t("event", "financial-result", "quarterly earnings reports, dividend announcements, and forward revenue guidance"),
    _t("event", "crisis-and-scandal", "corporate fraud, major lawsuits, cyber data breaches, product recalls, and public scandals"),
    _t("event", "workforce-management", "mass layoffs, workforce expansions, and executive leadership transitions"),
]

GEO = [
    _t("geo", "americas", "North and South America including the United States, Canada, Brazil, and broader Latin America"),
    _t("geo", "emea", "Europe, Middle East, and Africa including the European Union, UK, and Switzerland"),
    _t("geo", "apac", "Asia-Pacific region including China, Japan, India, Southeast Asia, and Oceania"),
    _t("geo", "global", "global macroeconomic trends affecting worldwide international markets collectively"),
]

ASSETS = [
    _t("asset", "public-markets", "public equities, stocks, government bonds, corporate credit, and ETFs"),
    _t("asset", "private-markets", "private equity, venture capital, hedge funds, and unlisted corporate debt"),
    _t("asset", "alternatives", "cryptocurrencies, raw commodities, precious metals like gold, and foreign exchange"),
    _t("asset", "cash-equivalents", "cash reserves, money market funds, and highly liquid short-term capital"),
]

STYLES = [
    _t("style", "conservative", "conservative investing focusing on capital preservation, defensive sectors, blue chips, and dividend income"),
    _t("style", "aggressive", "aggressive investing focusing on high-risk growth stocks, small-cap companies, and price momentum"),
]

THEMES = [
    _t("theme", "digital-transformation", "artificial intelligence, automation, cloud computing, cybersecurity, and advanced enterprise tech"),
    _t("theme", "sustainability-transition", "clean energy transition, circular economy, electric vehicles, and green technologies"),
    _t("theme", "demographic-shifts", "aging population trends, urbanization, smart cities, and shifting global wealth dynamics"),
    _t("theme", "frontier-innovation", "commercial space exploration, quantum computing, blockchain, and next-generation biotech cures"),
]

MACRO = [
    _t("macro", "monetary-policy", "central bank actions, interest rate hikes or cuts, inflation, and deflationary pressures"),
    _t("macro", "economic-growth", "GDP expansion, recession risks, employment data, and broad economic health"),
    _t("macro", "geopolitics-trade", "international trade wars, economic sanctions, cross-border tariffs, and sovereign debt crises"),
]

RISKS = [
    _t("risk", "financial-risk", "market volatility, severe liquidity crunches, credit defaults, and portfolio concentration issues"),
    _t("risk", "non-financial-risk", "reputational damage, cyber attacks, strict new regulations, and physical climate disasters"),
]

VALUES = [
    _t("values", "charitable-impact", "philanthropy, foundation endowments, local community support, and direct impact investing"),
    _t("values", "ethical-alignment", "faith-based investing, strict social justice initiatives, and negative screening of harmful industries"),
    _t("values", "future-generations", "family legacy planning, wealth preservation for heirs, and funding for academic or medical research"),
]

TOPICS = [
    _t("topic", "geopolitics-and-conflict", "domestic politics, national elections, wars, armed conflict, and international terrorism"),
    _t("topic", "health-and-environment", "global pandemics, public health policy, severe natural disasters, and climate legislation"),
    _t("topic", "society-and-culture", "scientific breakthroughs, sports entertainment, media trends, housing markets, and immigration"),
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
