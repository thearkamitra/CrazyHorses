"""Profile update helper: generate ClientDNA candidate from transcription
and apply updates on manager approval.
"""
from typing import Dict, Any
import json
from agents import call_llm
from database import SessionLocal, ClientDNA
from logger import get_logger

logger = get_logger("profile_update")


def suggest_profile_update(client_id: str, transcription_summary: str) -> Dict[str, Any]:
    """Call LLM to suggest a ClientDNA patch based on transcription summary.

    Returns a dict with suggested fields.
    """
    system = "You are an expert CRM assistant. Given CRM notes produce JSON with keys: extracted_values (list), restricted_sectors (list), restricted_regions (list), restricted_esg (list), background (string), communication_style (analytical|inspiring)."
    user = f"Client ID: {client_id}\nTranscription summary:\n{transcription_summary}\nReturn only JSON."
    res = call_llm([{"role":"system","content":system},{"role":"user","content":user}], json_mode=True)
    try:
        if not res:
            return {}
        suggested = json.loads(res)
        return suggested
    except Exception as e:
        logger.error(f"Failed to parse LLM suggestion: {e}")
        return {}


def apply_profile_update(client_id: str, patch: Dict[str, Any]) -> bool:
    session = SessionLocal()
    try:
        db = session.query(ClientDNA).filter(ClientDNA.client_id == client_id).first()
        if not db:
            db = ClientDNA(client_id=client_id)

        db.extracted_values = json.dumps(patch.get('extracted_values', []))
        db.restricted_sectors = json.dumps(patch.get('restricted_sectors', []))
        db.restricted_regions = json.dumps(patch.get('restricted_regions', []))
        db.restricted_esg = json.dumps(patch.get('restricted_esg', []))
        db.background = patch.get('background', db.background or '')
        db.communication_style = patch.get('communication_style', db.communication_style or 'analytical')
        session.merge(db)
        session.commit()
        return True
    except Exception as e:
        logger.error(f"Failed to apply profile update: {e}")
        session.rollback()
        return False
    finally:
        session.close()
