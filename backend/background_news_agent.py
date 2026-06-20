import os
import time
import json
import argparse
import datetime
from sqlalchemy.orm import Session
from database import SessionLocal, Client, ClientDNA, PortfolioPosition, ProcessedNews
from agents import evaluate_news_with_supervisor
from logger import get_logger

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
        # Run once on a random mock news headline
        import random
        headline = random.choice(MOCK_NEWS_FEED)
        logger.info(f"Running standalone compliance check...")
        check_all_clients_compliance(headline)
        return

    logger.info("Starting background news agent daemon. Checking news every 2 minutes.")
    index = 0
    try:
        while True:
            # Rotate news headline
            headline = MOCK_NEWS_FEED[index % len(MOCK_NEWS_FEED)]
            index += 1
            
            check_all_clients_compliance(headline)
            
            logger.info("Sleeping for 2 minutes...")
            time.sleep(120)
    except KeyboardInterrupt:
        logger.info("Background news agent daemon stopped by user.")

if __name__ == "__main__":
    main()
