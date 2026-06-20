import os

# Load .env file manually at the very start
base_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.abspath(os.path.join(base_dir, ".."))
env_path = os.path.join(root_dir, ".env")
if os.path.exists(env_path):
    with open(env_path, "r") as f:
        for line in f:
            if "=" in line and not line.startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ[k.strip()] = v.strip()

import csv
import datetime
import asyncio
from database import init_db, SessionLocal, Client, PortfolioPosition, CIORecommendation
from six_mcp_client import SixMcpClient, run_sync

mcp_client = SixMcpClient()
resolved_cache = {}

def enrich_row(isin, ticker, name):
    search_term = ""
    if isin and not isin.startswith("VAL") and not isin.startswith("CH1") and not isin.startswith("CH8") and not isin.startswith("US02079") and not isin.startswith("CH100"):
        search_term = isin.strip()
    elif ticker and not ticker.startswith("GPC") and not ticker.startswith("EPC") and not ticker.startswith("VAL"):
        search_term = ticker.strip()
    elif name and not name.startswith("Global Pharma") and not name.startswith("EcoPower"):
        search_term = name.strip()
        
    if not search_term:
        return None
        
    if search_term in resolved_cache:
        return resolved_cache[search_term]
        
    try:
        hits = run_sync(mcp_client.find_instrument(search_term, size=1))
        if hits:
            resolved_cache[search_term] = hits[0]
            if hits[0].get("isin"):
                resolved_cache[hits[0]["isin"]] = hits[0]
            if hits[0].get("name"):
                resolved_cache[hits[0]["name"]] = hits[0]
            return hits[0]
    except Exception as e:
        print(f"Error during SIX MCP resolution for '{search_term}': {e}")
    
    resolved_cache[search_term] = None
    return None

def parse_date(date_str):
    if not date_str:
        return None
    # Support ISO YYYY-MM-DD
    try:
        return datetime.datetime.strptime(date_str.split()[0], "%Y-%m-%d").date()
    except Exception:
        return None

def parse_float(val):
    if not val:
        return 0.0
    try:
        return float(str(val).replace(",", ""))
    except Exception:
        return 0.0

def ingest():
    print("Initializing Database...")
    init_db()
    
    session = SessionLocal()
    try:
        # Clear existing tables to ensure idempotency
        session.query(Client).delete()
        session.query(PortfolioPosition).delete()
        session.query(CIORecommendation).delete()
        
        # 1. Ingest Clients
        clients_data = [
            Client(id="schneider", name="Hubertus Schneider", investment_mandate="Balanced"),
            Client(id="huber", name="Marius Huber", investment_mandate="Defensive"),
            Client(id="raeber", name="Eugen Räber", investment_mandate="Defensive"),
            Client(id="ammann", name="Julian Ammann", investment_mandate="Growth")
        ]
        session.add_all(clients_data)
        session.commit()
        print("Ingested clients successfully.")
        
        # 2. Ingest Portfolios
        data_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        
        portfolio_mappings = {
            "schneider": "sample_portfolio_balanced.csv",
            "huber": "sample_portfolio_defensive.csv",
            "raeber": "sample_portfolio_defensive.csv",
            "ammann": "sample_portfolio_growth.csv"
        }
        
        for client_id, csv_filename in portfolio_mappings.items():
            csv_path = os.path.join(data_dir, csv_filename)
            if not os.path.exists(csv_path):
                print(f"Error: Portfolio file not found: {csv_path}")
                continue
                
            positions = []
            with open(csv_path, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                header = next(reader)
                # Map headers to indices
                header_map = {name.strip(): i for i, name in enumerate(header)}
                
                rows = list(reader)
                
                # Compute totals to calculate weights
                total_target = 0.0
                total_current = 0.0
                for row in rows:
                    if len(row) < len(header):
                        continue
                    t_val = parse_float(row[header_map["Target (CHF)"]])
                    c_val = parse_float(row[header_map["Current (CHF)"]])
                    total_target += t_val
                    total_current += c_val
                
                if total_target == 0.0: total_target = 1.0
                if total_current == 0.0: total_current = 1.0
                
                for row in rows:
                    if len(row) < len(header):
                        continue
                    
                    t_val = parse_float(row[header_map["Target (CHF)"]])
                    c_val = parse_float(row[header_map["Current (CHF)"]])
                    
                    target_w = (t_val / total_target) * 100.0
                    current_w = (c_val / total_current) * 100.0
                    
                    val_code = row[header_map["Valor"]].strip()
                    mic_code = row[header_map["MIC"]].strip() if "MIC" in header_map and row[header_map["MIC"]] else ""
                    ticker_code = row[header_map["Yahoo Ticker"]].strip() if "Yahoo Ticker" in header_map else ""
                    asset_name = row[header_map["Issuer / Asset"]].strip()
                    isin_code = row[header_map["ISIN"]].strip() if "ISIN" in header_map else ""
                    
                    hit = enrich_row(isin_code, ticker_code, asset_name)
                    if hit:
                        val_code = hit.get("valor") or val_code
                        mic_code = hit.get("mic") or mic_code or "XSWX"
                        isin_code = hit.get("isin") or isin_code
                        asset_name = hit.get("name") or asset_name
                        print(f"Enriched portfolio position: {asset_name} -> Valor: {val_code}, MIC: {mic_code}")
                    else:
                        mic_code = mic_code or "XSWX"
                    
                    pos = PortfolioPosition(
                        client_id=client_id,
                        valor=val_code,
                        mic=mic_code,
                        ticker=ticker_code,
                        asset_name=asset_name,
                        sector=row[header_map["Industry Group"]].strip() if "Industry Group" in header_map else "",
                        sub_asset_class=row[header_map["Sub-Asset Class"]].strip() if "Sub-Asset Class" in header_map else "",
                        region=row[header_map["Region"]].strip() if "Region" in header_map else "",
                        current_weight=current_w,
                        target_weight=target_w,
                        current_value_chf=c_val,
                        target_value_chf=t_val,
                        isin=isin_code,
                        is_conflict=False
                    )
                    positions.append(pos)
            
            # Inject demo conflict position
            if client_id == "schneider":
                positions.append(PortfolioPosition(
                    client_id=client_id, valor="VAL1002", mic="XSWX", ticker="GPC",
                    asset_name="Global Pharma Corp", sector="Healthcare",
                    sub_asset_class="Equities", region="Schweiz",
                    current_weight=12.5, target_weight=10.0,
                    current_value_chf=312500, target_value_chf=250000,
                    isin="CH1002", is_conflict=True
                ))
            elif client_id == "huber":
                positions.append(PortfolioPosition(
                    client_id=client_id, valor="VAL8001", mic="XSWX", ticker="EPC",
                    asset_name="EcoPower Corp", sector="Utilities",
                    sub_asset_class="Equities", region="Schweiz",
                    current_weight=8.0, target_weight=10.0,
                    current_value_chf=328000, target_value_chf=410000,
                    isin="CH8001", is_conflict=True
                ))
            elif client_id == "raeber":
                positions.append(PortfolioPosition(
                    client_id=client_id, valor="VAL6001", mic="XNAS", ticker="MSFT",
                    asset_name="Microsoft Corp", sector="Technology",
                    sub_asset_class="Equities", region="USA",
                    current_weight=24.5, target_weight=20.0,
                    current_value_chf=1519000, target_value_chf=1240000,
                    isin="US02079K3059", is_conflict=True
                ))
            elif client_id == "ammann":
                positions.append(PortfolioPosition(
                    client_id=client_id, valor="VAL7001", mic="XNAS", ticker="NVDA",
                    asset_name="NVIDIA Corp", sector="Technology",
                    sub_asset_class="Equities", region="USA",
                    current_weight=15.0, target_weight=20.0,
                    current_value_chf=270000, target_value_chf=360000,
                    isin="US67066G1040", is_conflict=True
                ))
                    
            session.add_all(positions)
            session.commit()
            print(f"Ingested {len(positions)} positions for client '{client_id}'.")
            
        # 3. Ingest CIO Recommendations
        cio_csv = os.path.join(data_dir, "cio_recommendation_list.csv")
        if os.path.exists(cio_csv):
            recs = []
            with open(cio_csv, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                header = next(reader)
                header_map = {name.strip(): i for i, name in enumerate(header)}
                
                for row in reader:
                    if len(row) < len(header):
                        continue
                        
                    val_code = row[header_map["Valor"]].strip() if "Valor" in header_map else ""
                    mic_code = row[header_map["MIC"]].strip() if "MIC" in header_map and row[header_map["MIC"]] else ""
                    ticker_code = row[header_map["Yahoo Ticker"]].strip() if "Yahoo Ticker" in header_map else ""
                    asset_name = row[header_map["Issuer / Asset"]].strip()
                    isin_code = row[header_map["ISIN"]].strip() if "ISIN" in header_map else ""
                    
                    hit = enrich_row(isin_code, ticker_code, asset_name)
                    if hit:
                        val_code = hit.get("valor") or val_code
                        mic_code = hit.get("mic") or mic_code or "XSWX"
                        isin_code = hit.get("isin") or isin_code
                        asset_name = hit.get("name") or asset_name
                        print(f"Enriched CIO recommendation: {asset_name} -> Valor: {val_code}, MIC: {mic_code}")
                    else:
                        mic_code = mic_code or "XSWX"
                        
                    rec = CIORecommendation(
                        rating=row[header_map["Rating"]].strip(),
                        rating_since=parse_date(row[header_map["Rating Since"]]),
                        asset_class=row[header_map["Asset Class"]].strip() if "Asset Class" in header_map else "",
                        sub_asset_class=row[header_map["Sub-Asset Class"]].strip() if "Sub-Asset Class" in header_map else "",
                        region=row[header_map["Region"]].strip() if "Region" in header_map else "",
                        industry_group=row[header_map["Industry Group"]].strip() if "Industry Group" in header_map else "",
                        issuer_asset=asset_name,
                        security_details=row[header_map["Security / Details"]].strip() if "Security / Details" in header_map else "",
                        isin=isin_code,
                        cio_view=row[header_map["CIO View"]].strip() if "CIO View" in header_map else "",
                        valor=val_code,
                        mic=mic_code,
                        yahoo_ticker=ticker_code,
                        as_of=parse_date(row[header_map["As Of"]]) if "As Of" in header_map else None
                    )
                    recs.append(rec)
            session.add_all(recs)
            session.commit()
            print(f"Ingested {len(recs)} CIO Recommendations successfully.")
        else:
            print(f"Warning: CIO recommendations file not found: {cio_csv}")
            
    except Exception as e:
        session.rollback()
        print(f"Error during ingestion: {e}")
        raise e
    finally:
        session.close()

if __name__ == "__main__":
    ingest()
