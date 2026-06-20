import os
import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, Date
from sqlalchemy.orm import declarative_base, sessionmaker

# Locate database relative to this file
BaseDir = os.path.dirname(os.path.abspath(__file__))
DbPath = os.path.join(BaseDir, "crazyhorses.db")
DbUrl = f"sqlite:///{DbPath}"

engine = create_engine(DbUrl, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Client(Base):
    __tablename__ = "clients"
    
    id = Column(String, primary_key=True, index=True) # e.g. "schneider", "huber", "raeber", "ammann"
    name = Column(String, nullable=False)
    investment_mandate = Column(String, nullable=False) # "Defensive", "Balanced", "Growth"

class ClientDNA(Base):
    __tablename__ = "client_dna"
    
    client_id = Column(String, primary_key=True, index=True)
    extracted_values = Column(Text, nullable=True) # JSON serialized list of strings
    restricted_sectors = Column(Text, nullable=True) # JSON serialized list of strings
    restricted_regions = Column(Text, nullable=True) # JSON serialized list of strings
    restricted_esg = Column(Text, nullable=True) # JSON serialized list of strings
    background = Column(Text, nullable=True)
    communication_style = Column(String, nullable=True) # "analytical" or "inspiring"
    last_updated = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class PortfolioPosition(Base):
    __tablename__ = "portfolios"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    client_id = Column(String, index=True, nullable=False)
    valor = Column(String, index=True, nullable=False)
    mic = Column(String, nullable=True)
    ticker = Column(String, nullable=True)
    asset_name = Column(String, nullable=False)
    sector = Column(String, nullable=True)
    sub_asset_class = Column(String, nullable=True)
    region = Column(String, nullable=True)
    current_weight = Column(Float, default=0.0) # in %
    target_weight = Column(Float, default=0.0) # in %
    current_value_chf = Column(Float, default=0.0)
    target_value_chf = Column(Float, default=0.0)
    isin = Column(String, nullable=True)
    is_conflict = Column(Boolean, default=False)

class CIORecommendation(Base):
    __tablename__ = "cio_recommendations"
    
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    rating = Column(String, nullable=False) # "BUY", "HOLD", "SELL"
    rating_since = Column(Date, nullable=True)
    asset_class = Column(String, nullable=True)
    sub_asset_class = Column(String, nullable=True)
    region = Column(String, nullable=True)
    industry_group = Column(String, nullable=True)
    issuer_asset = Column(String, nullable=False)
    security_details = Column(String, nullable=True)
    isin = Column(String, nullable=True)
    cio_view = Column(Text, nullable=True)
    valor = Column(String, nullable=True)
    mic = Column(String, nullable=True)
    yahoo_ticker = Column(String, nullable=True)
    as_of = Column(Date, nullable=True)

class ProcessedNews(Base):
    __tablename__ = "processed_news"
    
    id = Column(String, primary_key=True, index=True) # e.g. news ID or hash
    title = Column(String, nullable=False)
    source = Column(String, nullable=True)
    timestamp = Column(DateTime, nullable=True)
    affected_assets = Column(Text, nullable=True) # JSON serialized list of tickers/valors
    sentiment_score = Column(Float, default=0.0)
    conflict_reason = Column(Text, nullable=True)

class ClientStateCache(Base):
    __tablename__ = "client_state_cache"
    
    client_id = Column(String, primary_key=True, index=True)
    state_json = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class NarrativeCache(Base):
    __tablename__ = "narrative_caches"
    
    client_id = Column(String, primary_key=True, index=True)
    conflict_stock = Column(String, primary_key=True, index=True)
    replacement = Column(String, primary_key=True, index=True)
    analytical = Column(Text, nullable=False)
    inspiring = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class ClientComplianceAlert(Base):
    __tablename__ = "client_compliance_alerts"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    client_id = Column(String, index=True, nullable=False)
    news_id = Column(String, index=True, nullable=False)
    severity = Column(String, nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

class ClientNewsVerdict(Base):
    __tablename__ = "client_news_verdicts"
    
    client_id = Column(String, primary_key=True, index=True)
    news_id = Column(String, primary_key=True, index=True) # sha256 of title
    is_violation = Column(Boolean, default=False)
    affected_assets = Column(Text, nullable=True) # JSON serialized list
    sentiment_score = Column(Float, default=0.0)
    conflict_reason = Column(Text, nullable=True)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class SixPriceCache(Base):
    __tablename__ = "six_price_caches"
    
    listing_id = Column(String, primary_key=True, index=True) # e.g. "valor_mic"
    price_json = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_db_session():
    return SessionLocal()
