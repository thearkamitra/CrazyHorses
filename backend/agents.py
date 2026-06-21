import os
import csv
import json
import datetime
import httpx
import tomllib
import hashlib
from database import SessionLocal, Client, ClientDNA, PortfolioPosition, CIORecommendation, ProcessedNews, NarrativeCache, ClientNewsVerdict
from logger import get_logger
import vector_store as vs
from naive_eval import TAGS_BY_ID, using_real_backend

logger = get_logger("agents")

def load_prompts():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    prompt_path = os.path.join(base_dir, "prompt.toml")
    try:
        with open(prompt_path, "rb") as f:
            return tomllib.load(f)
    except Exception as e:
        logger.error(f"Failed to load prompt.toml: {e}")
        return {}

PROMPTS = load_prompts()

# Helper to call Phoeniqs LLM API
def call_llm(messages, json_mode=False):
    api_key = os.environ.get("PHOENIQS_API_KEY")
    api_url = os.environ.get("PHOENIQS_API_URL", "https://maas.phoeniqs.com/v1")
    model = os.environ.get("PHOENIQS_MODEL", "inference-gpt-oss-120b")
    
    if not api_key:
        # Return None to trigger offline simulation mode
        return None
        
    url = f"{api_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.1
    }
    if json_mode:
        # Some models require JSON instructions in the prompt as well
        payload["response_format"] = {"type": "json_object"}
        
    try:
        response = httpx.post(url, json=payload, headers=headers, timeout=30.0)
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        logger.error(f"HTTP call failed: {e}")
        return None

# Deterministic seed profiles for the demo personas (LLM-free DNA source).
SEED_DNA = {
    "raeber": {
        "extracted_values": ["Capital preservation", "Steady cash flow", "Conservative value", "Tangible assets"],
        "restricted_sectors": ["High-beta technology", "Software speculation"],
        "restricted_regions": ["USA"],
        "restricted_esg": [],
        "background": "Retired corporate CFO. Wealth stems from precision engineering firm sale. Extremely averse to US tech stocks and Silicon Valley valuation bubbles. Prefers stable global dividend paying assets.",
        "communication_style": "analytical"
    },
    "schneider": {
        "extracted_values": ["Chronic illness research", "Precision and corporate governance", "Medical innovation"],
        "restricted_sectors": ["Weapons", "Tobacco"],
        "restricted_regions": [],
        "restricted_esg": ["Direct controversial weapons"],
        "background": "Former executive at a Swiss pharmaceutical enterprise. Active corporate leader. Highly sensitive to healthcare quality and medical research compliance.",
        "communication_style": "analytical"
    },
    "huber": {
        "extracted_values": ["Environmental sustainability", "Peru reforestation", "Philanthropic legacy"],
        "restricted_sectors": ["Fossil fuel extraction", "Coal power"],
        "restricted_regions": [],
        "restricted_esg": ["Deforestation", "Coal mining"],
        "background": "Tech entrepreneur with a sustainable agriculture exit. Allocates significant dividend streams directly to Peru NGO reforestation efforts. Strictly ESG-centric.",
        "communication_style": "inspiring"
    },
    "ammann": {
        "extracted_values": ["Corporate reputation", "AI infrastructure", "Asymmetric growth"],
        "restricted_sectors": ["Labor exploitation", "Supply chain controversies"],
        "restricted_regions": [],
        "restricted_esg": ["Human rights violations"],
        "background": "Founder of a prominent Swiss retail brand. Focuses heavily on cost-of-capital, reputation risks, and structural AI growth trends.",
        "communication_style": "analytical"
    }
}

# 1. CRM Agent Node logic
def get_or_build_client_dna(client_id):
    session = SessionLocal()
    try:
        # Fetch name and mandate from clients table
        client = session.query(Client).filter(Client.id == client_id).first()
        client_name = client.name if client else "Unknown Client"
        mandate = client.investment_mandate if client else "Balanced"
        
        dna = session.query(ClientDNA).filter(ClientDNA.client_id == client_id).first()
        if dna:
            profile = {
                "extracted_values": json.loads(dna.extracted_values),
                "restricted_sectors": json.loads(dna.restricted_sectors),
                "restricted_regions": json.loads(dna.restricted_regions),
                "restricted_esg": json.loads(dna.restricted_esg),
                "background": dna.background,
                "communication_style": dna.communication_style
            }
            profile["name"] = client_name
            profile["risk_profile"] = mandate
            return profile
            
        # Deterministic seed profile (no LLM). The structured DNA used by the
        # swap/compliance logic comes from SEED_DNA; the tag association for
        # this client is handled separately via embeddings (vector_store).
        profile = SEED_DNA.get(client_id, {
            "extracted_values": [],
            "restricted_sectors": [],
            "restricted_regions": [],
            "restricted_esg": [],
            "background": "No background available.",
            "communication_style": "analytical"
        }).copy()
            
        # Save to database
        db_dna = ClientDNA(
            client_id=client_id,
            extracted_values=json.dumps(profile.get("extracted_values", [])),
            restricted_sectors=json.dumps(profile.get("restricted_sectors", [])),
            restricted_regions=json.dumps(profile.get("restricted_regions", [])),
            restricted_esg=json.dumps(profile.get("restricted_esg", [])),
            background=profile.get("background", ""),
            communication_style=profile.get("communication_style", "analytical"),
            last_updated=datetime.datetime.utcnow()
        )
        session.merge(db_dna)
        session.commit()
        
        profile["name"] = client_name
        profile["risk_profile"] = mandate
        return profile
        
    finally:
        session.close()

# 2. News Impact Evaluator (embedding / tag-space matching — no LLM)
# Min tag-space overlap to flag a news as relevant; min cosine to map a news to
# a holding. Only used with real embeddings; tune for the granite model via env.
NEWS_RELEVANCE_THRESHOLD = float(os.getenv("NEWS_RELEVANCE_THRESHOLD", "0.05"))
POSITION_MATCH_THRESHOLD = float(os.getenv("POSITION_MATCH_THRESHOLD", "0.2"))


def _load_crm_notes(client_id):
    """Concatenate a client's raw CRM notes (the rich text we embed for tags)."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(base_dir, "data", f"crm_{client_id}.csv")
    if not os.path.exists(csv_path):
        return ""
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader, None)
        rows = [f"- {row[0]}: {row[4]}" for row in reader if len(row) >= 5]
    return "\n".join(rows)


def _client_profile_text(dna_profile):
    """Flatten a client's DNA into one string."""
    chunks = [dna_profile.get("name", ""), dna_profile.get("background", "")]
    fields = [
        ("Values", dna_profile.get("extracted_values", [])),
        ("Avoided sectors", dna_profile.get("restricted_sectors", [])),
        ("Avoided regions", dna_profile.get("restricted_regions", [])),
        ("ESG exclusions", dna_profile.get("restricted_esg", [])),
    ]
    for label, values in fields:
        if values:
            chunks.append(f"{label}: {', '.join(values)}")
    return ". ".join(c for c in chunks if c)


def _client_embedding_text(client_id, dna_profile):
    """Profile text enriched with raw CRM notes — the text embedded for tags."""
    parts = [_client_profile_text(dna_profile), _load_crm_notes(client_id)[:2000]]
    return ". ".join(p for p in parts if p)


def _client_tags(client_id, dna_profile):
    """Return (qdrant_client, {tag_id: score}) for a client, indexing it once if needed."""
    qdrant = vs.get_qdrant_client()
    vs.ensure_tags_indexed(qdrant)
    tags = vs.get_user_tags(qdrant, client_id)
    if tags is None:
        name = dna_profile.get("name", client_id)
        tags = vs.upsert_user(qdrant, client_id, name, _client_embedding_text(client_id, dna_profile))
    return qdrant, tags


def _ensure_client_positions_indexed(qdrant, client_id):
    """Embed a client's portfolio holdings into Qdrant once (for news->asset mapping)."""
    if vs.count_positions(qdrant, client_id) > 0:
        return
    session = SessionLocal()
    try:
        positions = session.query(PortfolioPosition).filter(PortfolioPosition.client_id == client_id).all()
        items = [
            {
                "key": f"{client_id}:{p.ticker or p.asset_name}",
                "client_id": client_id,
                "ticker": p.ticker,
                "name": p.asset_name,
                "text": f"{p.asset_name}. {p.sector or ''} {p.region or ''}".strip(),
            }
            for p in positions
        ]
        vs.upsert_positions(qdrant, items)
    finally:
        session.close()


def _embedding_news_impact(client_id, dna_profile, news_title):
    """Tag-space relevance of a news to a client. Active only with real embeddings."""
    impact = {"is_violation": False, "affected_assets": [], "sentiment_score": 0.0, "conflict_reason": ""}
    if not using_real_backend():
        return impact
    try:
        qdrant, client_tags = _client_tags(client_id, dna_profile)
        score, shared = vs.tag_overlap(vs.news_tags(qdrant, news_title), client_tags)
    except Exception as e:
        logger.error(f"Embedding news match failed for {client_id}: {e}")
        return impact
    if shared and score >= NEWS_RELEVANCE_THRESHOLD:
        labels = [TAGS_BY_ID[t].label.split(",")[0] for t in shared if t in TAGS_BY_ID]
        impact["is_violation"] = True
        impact["sentiment_score"] = -min(1.0, round(score, 3))
        impact["conflict_reason"] = "This news overlaps your investment profile via: " + "; ".join(labels[:5]) + "."
        try:
            _ensure_client_positions_indexed(qdrant, client_id)
            impact["affected_assets"] = vs.affected_positions(
                qdrant, client_id, news_title, min_score=POSITION_MATCH_THRESHOLD
            )
        except Exception as e:
            logger.error(f"Embedding asset match failed for {client_id}: {e}")
    return impact


def index_all_clients():
    """Seed every DB client (tags + holdings) into Qdrant. Best-effort."""
    qdrant = vs.get_qdrant_client()
    vs.ensure_tags_indexed(qdrant)
    session = SessionLocal()
    try:
        client_ids = [c.id for c in session.query(Client).all()]
    finally:
        session.close()
    for client_id in client_ids:
        try:
            dna = get_or_build_client_dna(client_id)
            vs.upsert_user(qdrant, client_id, dna.get("name", client_id), _client_embedding_text(client_id, dna))
            _ensure_client_positions_indexed(qdrant, client_id)
            ensure_documents_indexed(client_id)
        except Exception as e:
            logger.error(f"Failed to index client {client_id} into Qdrant: {e}")


def ensure_clients_indexed():
    """Index all clients into Qdrant if the users collection is empty."""
    qdrant = vs.get_qdrant_client()
    try:
        if not qdrant.collection_exists(vs.USERS_COLLECTION) or qdrant.count(vs.USERS_COLLECTION).count == 0:
            index_all_clients()
    except Exception as e:
        logger.error(f"ensure_clients_indexed failed: {e}")


# --- RAG documents for the simulated-client chat -------------------------------
# The chat grounds the client's spoken reply on free-text documents retrieved
# from Qdrant: the client's own holdings/compliance verdicts plus the globally
# shared CIO recommendations and news feed.

def _build_client_documents(session, client_id):
    """Client-scoped RAG documents: portfolio holdings + compliance verdicts."""
    docs = []
    for p in session.query(PortfolioPosition).filter(PortfolioPosition.client_id == client_id).all():
        docs.append({
            "key": f"doc:{client_id}:portfolio:{p.id}",
            "client_id": client_id,
            "source": "portfolio",
            "content": (
                f"Portfolio holding: {p.asset_name} (ticker {p.ticker or 'n/a'}, sector {p.sector or 'n/a'}). "
                f"Current weight {p.current_weight:.1f}%, target {p.target_weight:.1f}%, "
                f"market value {p.current_value_chf:.0f} CHF. "
                f"{'Flagged as a compliance conflict.' if p.is_conflict else 'No conflict flagged.'}"
            ),
        })
    violations = session.query(ClientNewsVerdict).filter(
        ClientNewsVerdict.client_id == client_id,
        ClientNewsVerdict.is_violation == True,  # noqa: E712 (SQLAlchemy expression)
    ).all()
    for v in violations:
        news = session.query(ProcessedNews).filter(ProcessedNews.id == v.news_id).first()
        title = news.title if news else "compliance violation"
        docs.append({
            "key": f"doc:{client_id}:verdict:{v.news_id}",
            "client_id": client_id,
            "source": "verdict",
            "content": f"Compliance verdict on news '{title}': {v.conflict_reason or 'flagged as a violation'}.",
        })
    return docs


def _build_global_documents(session):
    """Globally shared RAG documents: CIO recommendations + recent news."""
    docs = []
    for rec in session.query(CIORecommendation).all():
        docs.append({
            "key": f"doc:cio:{rec.id}",
            "client_id": vs.GLOBAL_DOC_SCOPE,
            "source": "cio",
            "content": (
                f"CIO {rec.rating} recommendation: {rec.issuer_asset} (ticker {rec.yahoo_ticker or 'n/a'}, "
                f"region {rec.region or 'n/a'}, industry {rec.industry_group or 'n/a'}). View: {rec.cio_view or 'n/a'}."
            ),
        })
    recent_news = session.query(ProcessedNews).order_by(ProcessedNews.timestamp.desc()).limit(50).all()
    for news in recent_news:
        docs.append({
            "key": f"doc:news:{news.id}",
            "client_id": vs.GLOBAL_DOC_SCOPE,
            "source": "news",
            "content": f"News from {news.source or 'feed'}: {news.title}. {news.conflict_reason or ''}".strip(),
        })
    return docs


def ensure_documents_indexed(client_id):
    """Lazily embed a client's documents (and the global ones) into Qdrant."""
    qdrant = vs.get_qdrant_client()
    session = SessionLocal()
    try:
        if vs.count_documents(qdrant, client_id) == 0:
            vs.upsert_documents(qdrant, _build_client_documents(session, client_id))
        if vs.count_documents(qdrant, vs.GLOBAL_DOC_SCOPE) == 0:
            vs.upsert_documents(qdrant, _build_global_documents(session))
    finally:
        session.close()


def retrieve_context(client_id, query, top_k=5):
    """Top-k RAG documents (client + global) relevant to a query. Best-effort."""
    try:
        ensure_documents_indexed(client_id)
        return vs.retrieve_documents(vs.get_qdrant_client(), client_id, query, top_k=top_k)
    except Exception as e:
        logger.error(f"RAG retrieval failed for {client_id}: {e}")
        return []


def generate_client_response(client_id, dna_profile, transcript, top_k=5):
    """RAG-grounded simulated-client reply.

    Returns (response_text_or_None, sources). Returns None for the text when the
    LLM is unavailable so the caller can fall back to the scripted persona.
    """
    if not os.environ.get("PHOENIQS_API_KEY") or not (transcript and transcript.strip()):
        return None, []

    sources = retrieve_context(client_id, transcript, top_k=top_k)
    persona_system = PROMPTS.get("persona", {}).get("system_prompt", "")
    if not persona_system:
        return None, sources

    context_text = "\n".join(f"- [{s['source']}] {s['content']}" for s in sources) or "No additional context retrieved."
    user_content = (
        f"Client name: {dna_profile.get('name', client_id)}\n"
        f"Investment mandate: {dna_profile.get('risk_profile', 'Balanced')}\n"
        f"Communication style: {dna_profile.get('communication_style', 'analytical')}\n"
        f"Background: {dna_profile.get('background', '')}\n"
        f"Core values: {dna_profile.get('extracted_values', [])}\n"
        f"Excluded sectors: {dna_profile.get('restricted_sectors', [])}\n"
        f"ESG exclusions: {dna_profile.get('restricted_esg', [])}\n\n"
        f"Retrieved context (your portfolio, the bank's CIO recommendations, recent news):\n{context_text}\n\n"
        f"Conversation with your Relationship Manager so far:\n{transcript}\n\n"
        f"Respond in character as the client to the RM's most recent message."
    )
    res = call_llm([
        {"role": "system", "content": persona_system},
        {"role": "user", "content": user_content},
    ], json_mode=False)
    return (res.strip() if res else None), sources


def _keyword_fallback_impact(client_id, news_title):
    """Deterministic curated triggers for the demo personas (offline safety net)."""
    low_news = news_title.lower()
    if client_id == "schneider" and ("recall" in low_news or "fda" in low_news or "pharma regulatory" in low_news):
        return {
            "is_violation": True,
            "affected_assets": ["GPC"],
            "sentiment_score": -0.8,
            "conflict_reason": "Global Pharma Corp (GPC) faced an immediate FDA recall on its primary line of products, leading to a projected 30% drop in revenue. This introduces severe regulatory risk.",
        }
    if client_id == "huber" and ("coal" in low_news or "fossil" in low_news):
        return {
            "is_violation": True,
            "affected_assets": ["EPC"],
            "sentiment_score": -0.7,
            "conflict_reason": "EcoPower Corp acquired a coal plant, violating your strict exclusion of fossil fuel extraction and coal power.",
        }
    return {"is_violation": False, "affected_assets": [], "sentiment_score": 0.0, "conflict_reason": ""}


def _evaluate_news(client_id, dna_profile, news_title):
    """Combine curated demo triggers with embedding relevance (curated wins)."""
    curated = _keyword_fallback_impact(client_id, news_title)
    if curated["is_violation"]:
        return curated
    return _embedding_news_impact(client_id, dna_profile, news_title)


def _news_hash(news_title):
    return hashlib.sha256(news_title.encode("utf-8")).hexdigest()


def _cached_verdict(session, client_id, news_title):
    cached = session.query(ClientNewsVerdict).filter(
        ClientNewsVerdict.client_id == client_id,
        ClientNewsVerdict.news_id == _news_hash(news_title),
    ).first()
    if not cached:
        return None
    return json.loads(cached.affected_assets or "[]"), cached.sentiment_score, cached.conflict_reason


def _store_verdict(session, client_id, news_title, impact):
    session.merge(ClientNewsVerdict(
        client_id=client_id,
        news_id=_news_hash(news_title),
        is_violation=bool(impact.get("is_violation", False)),
        affected_assets=json.dumps(impact.get("affected_assets", [])),
        sentiment_score=impact.get("sentiment_score", 0.0),
        conflict_reason=impact.get("conflict_reason", ""),
        updated_at=datetime.datetime.utcnow(),
    ))
    session.commit()


def evaluate_news_impact(client_id, dna_profile, news_title):
    """Tag-space news relevance for a client (replaces the former LLM call)."""
    session = SessionLocal()
    try:
        cached = _cached_verdict(session, client_id, news_title)
        if cached is not None:
            return cached
        impact = _evaluate_news(client_id, dna_profile, news_title)
        _store_verdict(session, client_id, news_title, impact)
        return impact["affected_assets"], impact["sentiment_score"], impact["conflict_reason"]
    finally:
        session.close()

# 3. Swap Universe Filter & Recommender
def filter_swap_universe(cio_recommendations, client_dna):
    filtered_list = []
    forbidden_sectors = [s.lower() for s in client_dna.get("restricted_sectors", [])]
    forbidden_regions = [r.lower() for r in client_dna.get("restricted_regions", [])]
    forbidden_esg = [e.lower() for e in client_dna.get("restricted_esg", [])]
    
    for rec in cio_recommendations:
        # Exclude SELLS
        if rec.rating == "SELL":
            continue
            
        region = rec.region.lower() if rec.region else ""
        industry = rec.industry_group.lower() if rec.industry_group else ""
        sub_class = rec.sub_asset_class.lower() if rec.sub_asset_class else ""
        
        # 1. Geographic checks (e.g. Räber's US Tech exclusion)
        is_us_tech = ("usa" in region or "united states" in region) and ("tech" in industry or "technology" in industry or "information technology" in industry)
        if any(r in region for r in forbidden_regions) and is_us_tech:
            continue
            
        # 2. Sector exclusions
        if any(sec in industry or sec in sub_class for sec in forbidden_sectors):
            continue
            
        # 3. ESG checks
        # If the user has deforestation exclusions, and the asset is in materials/timber not aligned
        if "coal" in forbidden_esg and "coal" in rec.cio_view.lower():
            continue
            
        filtered_list.append(rec)
        
    return filtered_list

# Fallback Narratives
FALLBACK_NARRATIVES = {
    "schneider": {
        "analytical": "Dr. Schneider, we suggest reallocating the 12.5% position in Global Pharma Corp to the Swiss Biotech Fund (SBT). The recent FDA recalls for GPC introduce tail-risk. Swiss Biotech Fund historical volatility is 4.2% lower with comparable upside, maintaining sector exposure while reducing single-stock correlation risk.",
        "inspiring": "Dr. Schneider, aligning with your career-long dedication to Swiss innovation, we recommend transitioning your holdings from GPC into the Swiss Biotech Fund. This pivot channels capital into the next generation of pioneering Swiss biotech research, fostering local scientific breakthrough while securing a stable future for your portfolio."
    },
    "huber": {
        "analytical": "Mr. Huber, we advise divestment from EcoPower Corp (EPC) due to its recent coal plant acquisition, which breaches your ESG policy. We propose moving the 8.0% position into the Global Reforestation Fund (GRF). GRF has a AA ESG rating and offers direct equity exposure to timberlands yielding 5.8% annualized returns, while removing fossil fuel compliance drift.",
        "inspiring": "Mr. Huber, let's take your portfolio's green mandate to the next level. In response to EcoPower's pivot to coal, we recommend moving your funds to the Global Reforestation Fund. By investing in live forestry assets, your capital directly funds the reforestation of degraded ecosystems, transforming trees into carbon sinks and growing your legacy alongside the forests."
    },
    "raeber": {
        "analytical": "Mrs. Räber, your portfolio has a 4.5pp upward drift in USA Tech (Microsoft) violating the 20.0% mandate cap. We recommend selling Microsoft down to 20% and redirecting the excess 4.5% into the Euro Stoxx Tech ETF (EUST). This action eliminates the mandate violation while maintaining tech sector exposure with a tracking error under 1.1%.",
        "inspiring": "Mrs. Räber, to preserve the balanced geographical anchor of your assets, we propose rebalancing your Microsoft outperformance. By transitioning the excess 4.5% tech exposure to the Euro Stoxx Tech ETF, we lock in gains from the US tech rally and reinforce the stable, multi-currency foundation of your portfolio."
    },
    "ammann": {
        "analytical": "Mr. Ammann, your portfolio shows a 5.0% underweight deviation in AI technology. We suggest trimming Swiss Re (SREN) which is currently 5.0% overweight, and purchasing additional shares of NVIDIA Corp (NVDA). This transaction returns your portfolio to its target 20% AI asset mix, capitalizing on current market pricing.",
        "inspiring": "Mr. Ammann, let's power your investments with the engine of computing's future. By trimming your traditional financials position, we can top up your investment in NVIDIA, bringing your AI allocation back to the targeted 20%. This ensures your portfolio remains positioned at the absolute forefront of the global cognitive revolution."
    }
}

def generate_swap_narratives(client_id, client_dna, conflict_stock, replacement, reason):
    session = SessionLocal()
    try:
        # Check in NarrativeCache first
        cached = session.query(NarrativeCache).filter(
            NarrativeCache.client_id == client_id,
            NarrativeCache.conflict_stock == conflict_stock,
            NarrativeCache.replacement == replacement
        ).first()
        if cached:
            return {"analytical": cached.analytical, "inspiring": cached.inspiring}

        system_prompt = PROMPTS.get("swap", {}).get("system_prompt", "")
        user_content = f"Client Background: {client_dna.get('background')}\nConflict: {conflict_stock}\nReplacement: {replacement}\nReason: {reason}"
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]
        
        res = call_llm(messages, json_mode=True)
        narratives = None
        if res:
            try:
                narratives = json.loads(res)
            except Exception:
                narratives = None
                
        if not narratives:
            narratives = FALLBACK_NARRATIVES.get(client_id, {
                "analytical": f"We recommend swapping {conflict_stock} for {replacement} because of: {reason}.",
                "inspiring": f"Align your investments with your purpose by swapping {conflict_stock} for {replacement}."
            })
            
        # Save to NarrativeCache
        if narratives:
            db_narrative = NarrativeCache(
                client_id=client_id,
                conflict_stock=conflict_stock,
                replacement=replacement,
                analytical=narratives.get("analytical", ""),
                inspiring=narratives.get("inspiring", ""),
                updated_at=datetime.datetime.utcnow()
            )
            session.merge(db_narrative)
            session.commit()
            
        return narratives
    finally:
        session.close()

def evaluate_news_with_supervisor(client_id, dna_profile, news_title):
    """Backward-compatible entry point: news matching is now embedding-based.

    The former junior+supervisor LLM pair is replaced by the deterministic
    tag-space relevance in evaluate_news_impact, so callers stay unchanged.
    """
    return evaluate_news_impact(client_id, dna_profile, news_title)

