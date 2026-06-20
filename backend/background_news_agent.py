import os
import time
import json
import argparse
import datetime
import hashlib
from sqlalchemy.orm import Session
from database import SessionLocal, Client, ClientDNA, PortfolioPosition, ProcessedNews
from agents import evaluate_news_with_supervisor
from logger import get_logger
from news_api import fetch_latest_headlines
from six_mcp_client import SixMcpClient, run_sync

logger = get_logger("background_news_agent")

# A rotating list of test news headlines to simulate a live news feed
MOCK_NEWS_FEED = [
    "FDA issues immediate product recall for Global Pharma Corp primary drug line",
    "EcoPower Corp shifts focus by acquiring a coal-fired energy plant in Europe",
    "US Technology valuations surge past historical bubble levels as chip stocks rally",
    "Swiss Re AG posts quarterly losses following severe global climate weather claims",
    "New environmental mandate forces strict penalties for corporations linked to deforestation",
    "Global chip shortage affects supply chains for major hardware developers",
    "Regulatory audits reveal labor violations in supply chains for European retail brands"
]

def check_all_clients_compliance(news_headline: str):
    """Run compliance checks for all clients in the database against the given headline."""
    session = SessionLocal()
    try:
        # Load all clients
        clients = session.query(Client).all()
        logger.info(f"--- Starting Compliance Check for Headline: '{news_headline}' ---")
        
        for client in clients:
            client_id = client.id
            # Get DNA
            dna_rec = session.query(ClientDNA).filter(ClientDNA.client_id == client_id).first()
            if not dna_rec:
                logger.warning(f"No DNA profile found for client '{client_id}'. Skipping news check.")
                continue
                
            dna_profile = {
                "extracted_values": json.loads(dna_rec.extracted_values),
                "restricted_sectors": json.loads(dna_rec.restricted_sectors),
                "restricted_regions": json.loads(dna_rec.restricted_regions),
                "restricted_esg": json.loads(dna_rec.restricted_esg),
                "background": dna_rec.background,
                "communication_style": dna_rec.communication_style
            }
            
            # Check compliance with supervisor News Agent
            affected, sentiment, reason = evaluate_news_with_supervisor(client_id, dna_profile, news_headline)
            
            if reason:
                logger.warning(f"[VIOLATION DETECTED] Client: {client.name} | Affected Assets: {affected} | Reason: {reason}")
                
                # Flag the conflict in PortfolioPosition table directly for live UI rendering
                db_positions = session.query(PortfolioPosition).filter(PortfolioPosition.client_id == client_id).all()
                flagged_any = False
                for pos in db_positions:
                    pos_ticker = pos.ticker
                    pos_name = pos.asset_name
                    if any((aff and ((pos_ticker and aff.lower() in pos_ticker.lower()) or (pos_name and aff.lower() in pos_name.lower()))) for aff in affected):
                        pos.is_conflict = True
                        flagged_any = True
                        logger.info(f"Flagged database portfolio conflict: {pos_name} ({pos_ticker})")
                        
                if flagged_any:
                    session.commit()
            else:
                logger.info(f"[COMPLIANT] Client: {client.name} | No conflicts detected.")
                
        logger.info("--- Compliance Check Completed ---")
    except Exception as e:
        logger.error(f"Error during compliance check: {e}")
        session.rollback()
    finally:
        session.close()


def _make_article_id(title: str, published_at: str, url: str | None) -> str:
    if url:
        return url
    key = (title or "") + (published_at or "")
    return hashlib.sha256(key.encode("utf-8")).hexdigest()

def main():
    parser = argparse.ArgumentParser(description="2-Minute Background News Agent Daemon")
    parser.add_argument("--run-once", action="store_true", help="Run a single compliance audit check and exit")
    args = parser.parse_args()
    
    # Load env variables manually if needed
    base_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(base_dir, ".."))
    env_path = os.path.join(root_dir, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            for line in f:
                if "=" in line and not line.startswith("#"):
                    k, v = line.strip().split("=", 1)
                    os.environ[k.strip()] = v.strip()

    if args.run_once:
        logger.info("Running single fetch from NewsAPI (or mock) and processing new headlines...")
    else:
        logger.info("Starting background news agent daemon. Checking news every 2 minutes.")

    last_checked = None
    try:
        while True:
            # Fetch headlines from NewsAPI when configured, otherwise use mock rotation
            articles = []
            try:
                articles = fetch_latest_headlines(since_datetime=last_checked, page_size=20)
            except Exception:
                articles = []

            if not articles:
                # Fallback to mock rotation when NewsAPI not configured or fetch failed
                import random
                articles = [{"title": random.choice(MOCK_NEWS_FEED), "url": None, "source": "mock", "publishedAt": datetime.datetime.utcnow().isoformat(), "description": None}]

            # Process articles (newest to oldest)
            for art in articles:
                title = art.get("title") or ""
                url = art.get("url")
                published = art.get("publishedAt")
                art_id = _make_article_id(title, published, url)

                session = SessionLocal()
                try:
                    existing = session.query(ProcessedNews).filter(ProcessedNews.id == art_id).first()
                    if existing:
                        session.close()
                        continue

                    # Save minimal record to DB
                    ts = None
                    try:
                        if published:
                            # handle trailing Z
                            ts = datetime.datetime.fromisoformat(published.replace("Z", "+00:00"))
                    except Exception:
                        ts = datetime.datetime.utcnow()

                    db_news = ProcessedNews(
                        id=art_id,
                        title=title,
                        source=art.get("source") or "newsapi",
                        timestamp=ts,
                        affected_assets=json.dumps([]),
                        sentiment_score=0.0,
                        conflict_reason=""
                    )
                    session.merge(db_news)
                    session.commit()
                except Exception as e:
                    logger.error(f"Failed to persist article {art_id}: {e}")
                    session.rollback()
                finally:
                    session.close()

                # Phase 2: Attempt FastMCP / SIX instrument resolution if configured
                try:
                    six_token = os.environ.get('SIX_MCP_TOKEN')
                    if six_token:
                        try:
                            client = SixMcpClient()
                            if client.configured:
                                # Best-effort synchronous wrapper over async find_instrument
                                try:
                                    res = run_sync(client.find_instrument(title, size=5))
                                except Exception as e:
                                    logger.error(f"SixMcpClient lookup failed for '{title}': {e}")
                                    res = []

                                # Extract identifiers (prefer valor, then ticker, then name)
                                ids = []
                                for r in (res or []):
                                    if r.get('valor'):
                                        ids.append(r.get('valor'))
                                    elif r.get('ticker'):
                                        ids.append(r.get('ticker'))
                                    elif r.get('name'):
                                        ids.append(r.get('name'))

                                if ids:
                                    # Update the DB record with resolved assets
                                    s2 = SessionLocal()
                                    try:
                                        rec = s2.query(ProcessedNews).filter(ProcessedNews.id == art_id).first()
                                        if rec:
                                            rec.affected_assets = json.dumps(ids)
                                            s2.commit()
                                            logger.info(f"Updated processed_news {art_id} with resolved assets: {ids}")
                                    except Exception as e:
                                        logger.error(f"Failed to update processed_news with instruments: {e}")
                                        s2.rollback()
                                    finally:
                                        s2.close()
                        except Exception:
                            logger.exception("SixMcpClient initialization failed")
                except Exception as e:
                    logger.error(f"Error during instrument resolution: {e}")

                # Run compliance check for the headline
                try:
                    check_all_clients_compliance(title)
                except Exception as e:
                    logger.error(f"Error running compliance check for headline '{title}': {e}")

            # Update last_checked to now to avoid re-fetching the same window
            last_checked = datetime.datetime.utcnow()

            if args.run_once:
                break

            logger.info("Sleeping for 2 minutes...")
            time.sleep(120)
    except KeyboardInterrupt:
        logger.info("Background news agent daemon stopped by user.")

if __name__ == "__main__":
    main()
