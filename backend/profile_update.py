"""Profile update helper: derive a ClientDNA candidate from a transcription
and apply updates on manager approval.

Tag association is embedding-based (vector_store), not LLM: the transcription is
matched against the tag taxonomy and the most relevant tag labels are merged
into the client's values. Structured exclusions are carried over unchanged.
"""
from typing import Dict, Any
import json
import vector_store as vs
from naive_eval import TAGS_BY_ID
from database import SessionLocal, ClientDNA
from logger import get_logger

logger = get_logger("profile_update")


def _current_dna(client_id: str) -> Dict[str, Any]:
    session = SessionLocal()
    try:
        dna = session.query(ClientDNA).filter(ClientDNA.client_id == client_id).first()
        if not dna:
            return {
                "extracted_values": [],
                "restricted_sectors": [],
                "restricted_regions": [],
                "restricted_esg": [],
                "background": "",
                "communication_style": "analytical",
            }
        return {
            "extracted_values": json.loads(dna.extracted_values or "[]"),
            "restricted_sectors": json.loads(dna.restricted_sectors or "[]"),
            "restricted_regions": json.loads(dna.restricted_regions or "[]"),
            "restricted_esg": json.loads(dna.restricted_esg or "[]"),
            "background": dna.background or "",
            "communication_style": dna.communication_style or "analytical",
        }
    finally:
        session.close()


def _tags_from_text(text: str) -> list:
    """Most relevant tag labels for a free-text transcription (embedding-based)."""
    try:
        qdrant = vs.get_qdrant_client()
        vs.ensure_tags_indexed(qdrant)
        tag_ids = vs.news_tags(qdrant, text)
        return [TAGS_BY_ID[t].label.split(",")[0] for t in tag_ids if t in TAGS_BY_ID]
    except Exception as e:
        logger.error(f"Failed to derive tags from transcription: {e}")
        return []


def suggest_profile_update(client_id: str, transcription_summary: str) -> Dict[str, Any]:
    """Suggest a ClientDNA patch by enriching values with transcription tags.

    Returns a full DNA dict (so apply_profile_update preserves existing fields).
    """
    patch = _current_dna(client_id)
    new_values = _tags_from_text(transcription_summary)
    patch["extracted_values"] = list(dict.fromkeys(patch["extracted_values"] + new_values))
    return patch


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
