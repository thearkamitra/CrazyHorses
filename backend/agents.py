import os
import csv
import json
import datetime
import httpx
import tomllib
import hashlib
from database import SessionLocal, Client, ClientDNA, PortfolioPosition, CIORecommendation, ProcessedNews, NarrativeCache, ClientNewsVerdict
from logger import get_logger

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

# Fallback DNA data when LLM key is not provided
FALLBACK_DNA = {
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
            
        # Load raw CRM notes
        notes_text = ""
        base_dir = os.path.dirname(os.path.abspath(__file__))
        csv_path = os.path.join(base_dir, "data", f"crm_{client_id}.csv")
        if os.path.exists(csv_path):
            with open(csv_path, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                next(reader)
                rows = [f"- {row[0]}: {row[4]}" for row in reader if len(row) >= 5]
                notes_text = "\n".join(rows)
                
        # LLM prompt from prompt.toml
        crm_system = PROMPTS.get("crm", {}).get("system_prompt", "")
        messages = [
            {"role": "system", "content": crm_system},
            {"role": "user", "content": f"Client ID: {client_id}\nCRM Notes:\n{notes_text}"}
        ]
        
        result_json = call_llm(messages, json_mode=True)
        
        profile = None
        if result_json:
            try:
                profile = json.loads(result_json)
            except Exception:
                profile = None
                
        if not profile:
            profile = FALLBACK_DNA.get(client_id, {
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

# 2. News Impact Evaluator
def evaluate_news_impact(client_id, dna_profile, news_title):
    session = SessionLocal()
    try:
        # Check if already processed using stable sha256 hash
        news_hash = hashlib.sha256(news_title.encode("utf-8")).hexdigest()
        cached_verdict = session.query(ClientNewsVerdict).filter(
            ClientNewsVerdict.client_id == client_id,
            ClientNewsVerdict.news_id == news_hash
        ).first()
        if cached_verdict:
            return json.loads(cached_verdict.affected_assets or "[]"), cached_verdict.sentiment_score, cached_verdict.conflict_reason
            
        system_prompt = PROMPTS.get("news", {}).get("system_prompt", "")
        user_content = f"Client DNA Exclusions:\n- Sectors: {dna_profile.get('restricted_sectors')}\n- ESG Exclusions: {dna_profile.get('restricted_esg')}\nNews Headline: {news_title}"
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ]
        
        res = call_llm(messages, json_mode=True)
        impact = None
        if res:
            try:
                impact = json.loads(res)
            except Exception:
                impact = None
                
        if not impact:
            # Fallback rules
            impact = {"is_violation": False, "affected_assets": [], "sentiment_score": 0.0, "conflict_reason": ""}
            low_news = news_title.lower()
            if "recall" in low_news or "fda" in low_news or "pharma regulatory" in low_news:
                if client_id == "schneider":
                    impact = {
                        "is_violation": True,
                        "affected_assets": ["GPC"],
                        "sentiment_score": -0.8,
                        "conflict_reason": "Global Pharma Corp (GPC) faced an immediate FDA recall on its primary line of products, leading to a projected 30% drop in revenue. This introduces severe regulatory risk."
                    }
            elif "coal" in low_news or "fossil" in low_news:
                if client_id == "huber":
                    impact = {
                        "is_violation": True,
                        "affected_assets": ["EPC"],
                        "sentiment_score": -0.7,
                        "conflict_reason": "EcoPower Corp acquired a coal plant, violating your strict exclusion of fossil fuel extraction and coal power."
                    }
                    
        # Save to verdicts table instead of news feed
        db_verdict = ClientNewsVerdict(
            client_id=client_id,
            news_id=news_hash,
            is_violation=bool(impact.get("is_violation", False)),
            affected_assets=json.dumps(impact.get("affected_assets", [])),
            sentiment_score=impact.get("sentiment_score", 0.0),
            conflict_reason=impact.get("conflict_reason", ""),
            updated_at=datetime.datetime.utcnow()
        )
        session.merge(db_verdict)
        session.commit()
        
        return impact.get("affected_assets", []), impact.get("sentiment_score", 0.0), impact.get("conflict_reason", "")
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
    """Supervisor-connected news agent. Junior evaluates, Supervisor checks & approves."""
    session = SessionLocal()
    try:
        # Check if already processed using stable sha256 hash
        news_hash = hashlib.sha256(news_title.encode("utf-8")).hexdigest()
        cached_verdict = session.query(ClientNewsVerdict).filter(
            ClientNewsVerdict.client_id == client_id,
            ClientNewsVerdict.news_id == news_hash
        ).first()
        if cached_verdict:
            return json.loads(cached_verdict.affected_assets or "[]"), cached_verdict.sentiment_score, cached_verdict.conflict_reason
            
        # 1. Junior News Agent Call
        news_system = PROMPTS.get("news", {}).get("system_prompt", "")
        user_content = f"Client DNA Exclusions:\n- Sectors: {dna_profile.get('restricted_sectors')}\n- ESG Exclusions: {dna_profile.get('restricted_esg')}\nNews Headline: {news_title}"
        messages = [
            {"role": "system", "content": news_system},
            {"role": "user", "content": user_content}
        ]
        
        res = call_llm(messages, json_mode=True)
        impact = None
        if res:
            try:
                impact = json.loads(res)
            except Exception:
                impact = None
                
        if not impact:
            # Fallback rules
            impact = {"is_violation": False, "affected_assets": [], "sentiment_score": 0.0, "conflict_reason": ""}
            low_news = news_title.lower()
            if "recall" in low_news or "fda" in low_news or "pharma regulatory" in low_news:
                if client_id == "schneider":
                    impact = {
                        "is_violation": True,
                        "affected_assets": ["GPC"],
                        "sentiment_score": -0.8,
                        "conflict_reason": "Global Pharma Corp (GPC) faced an immediate FDA recall on its primary line of products, leading to a projected 30% drop in revenue. This introduces severe regulatory risk."
                    }
            elif "coal" in low_news or "fossil" in low_news:
                if client_id == "huber":
                    impact = {
                        "is_violation": True,
                        "affected_assets": ["EPC"],
                        "sentiment_score": -0.7,
                        "conflict_reason": "EcoPower Corp acquired a coal plant, violating your strict exclusion of fossil fuel extraction and coal power."
                    }
                    
        # 2. Supervisor Agent Call
        supervisor_system = PROMPTS.get("supervisor", {}).get("system_prompt", "")
        supervisor_content = (
            f"Client DNA:\n"
            f"- Background: {dna_profile.get('background')}\n"
            f"- Restricted Sectors: {dna_profile.get('restricted_sectors')}\n"
            f"- Restricted ESG Exclusions: {dna_profile.get('restricted_esg')}\n\n"
            f"Junior Agent Evaluation:\n"
            f"- Is Violation? {impact.get('is_violation')}\n"
            f"- Affected Assets: {impact.get('affected_assets')}\n"
            f"- Sentiment Score: {impact.get('sentiment_score')}\n"
            f"- Conflict Reason: {impact.get('conflict_reason')}\n\n"
            f"Headline under review: {news_title}"
        )
        
        super_messages = [
            {"role": "system", "content": supervisor_system},
            {"role": "user", "content": supervisor_content}
        ]
        
        super_res = call_llm(super_messages, json_mode=True)
        supervisor_decision = None
        if super_res:
            try:
                supervisor_decision = json.loads(super_res)
            except Exception:
                supervisor_decision = None
                
        if supervisor_decision:
            is_approved = supervisor_decision.get("is_approved", False)
            if is_approved:
                impact["is_violation"] = True
                impact["conflict_reason"] = supervisor_decision.get("conflict_reason") or impact.get("conflict_reason")
                impact["sentiment_score"] = supervisor_decision.get("sentiment_score") or impact.get("sentiment_score")
                logger.info(f"[Supervisor] Approved violation for client {client_id}: {impact['conflict_reason']}")
            else:
                impact["is_violation"] = False
                impact["affected_assets"] = []
                impact["conflict_reason"] = ""
                impact["sentiment_score"] = 0.0
                logger.info(f"[Supervisor] Rejected violation for client {client_id}.")
        else:
            # If supervisor check fails or returns empty, check fallback scenario
            if impact.get("is_violation"):
                logger.info(f"[Supervisor Fallback] Auto-approving junior violation for {client_id} due to supervisor failure.")
            else:
                logger.info(f"[Supervisor Fallback] No violation detected by junior agent for {client_id}.")
            
        # Save to verdicts table instead of news feed
        db_verdict = ClientNewsVerdict(
            client_id=client_id,
            news_id=news_hash,
            is_violation=bool(impact.get("is_violation", False)),
            affected_assets=json.dumps(impact.get("affected_assets", [])),
            sentiment_score=impact.get("sentiment_score", 0.0),
            conflict_reason=impact.get("conflict_reason", ""),
            updated_at=datetime.datetime.utcnow()
        )
        session.merge(db_verdict)
        session.commit()
        
        return impact.get("affected_assets", []), impact.get("sentiment_score", 0.0), impact.get("conflict_reason", "")
    finally:
        session.close()

