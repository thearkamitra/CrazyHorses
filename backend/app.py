import os
import json
import base64
import tempfile
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List

from state import AgentWorkflowState
from graph import graph_app
from stt import get_transcriber, HAS_WHISPER

app = FastAPI(title="CrazyHorses Backend API")

# Enable CORS for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session state dictionary
# In a real app, this would be backed by Redis or SQLite
sessions: Dict[str, AgentWorkflowState] = {}

class ClientResponse(BaseModel):
    client_id: str
    name: str
    risk_profile: str
    esg_focus: str
    background: str

@app.get("/api/clients")
def get_clients() -> List[ClientResponse]:
    """Returns a list of available client personas."""
    try:
        dir_path = os.path.dirname(os.path.abspath(__file__))
        json_path = os.path.join(dir_path, "crm_data.json")
        with open(json_path, "r") as f:
            data = json.load(f)
        
        return [
            ClientResponse(
                client_id=cid,
                name=info.get("name", ""),
                risk_profile=info.get("risk_profile", ""),
                esg_focus=info.get("esg_focus", ""),
                background=info.get("background", "")
            )
            for cid, info in data.items()
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/client/{client_id}")
def get_client_details(client_id: str) -> Dict[str, Any]:
    """Returns full CRM and portfolio details for a specific client."""
    dir_path = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(dir_path, "crm_data.json")
    try:
        with open(json_path, "r") as f:
            data = json.load(f)
        if client_id not in data:
            raise HTTPException(status_code=404, detail="Client not found")
        return data[client_id]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def run_workflow(client_id: str, transcript_add: str = "", clear: bool = False) -> AgentWorkflowState:
    """Runs the LangGraph state graph for the client and updates session state."""
    # Retrieve or initialize session state
    if client_id not in sessions or clear:
        sessions[client_id] = AgentWorkflowState(
            client_id=client_id,
            crm_dna={},
            portfolio_holdings=[],
            active_alerts=[],
            proposed_swaps=[],
            generated_narratives={},
            call_transcript_buffer="",
            ui_hints=[],
            client_verbal_response=""
        )
    
    state = sessions[client_id]
    
    # Update transcript buffer if new content is provided
    if transcript_add:
        # Separate entries with a space
        if state["call_transcript_buffer"]:
            state["call_transcript_buffer"] += " " + transcript_add
        else:
            state["call_transcript_buffer"] = transcript_add
            
    # Run through LangGraph
    new_state = graph_app.invoke(state)
    
    # Store updated state back to session
    sessions[client_id] = new_state
    return new_state

@app.post("/api/client/{client_id}/reset")
def reset_client_state(client_id: str):
    """Resets the state graph for the given client."""
    run_workflow(client_id, clear=True)
    return {"status": "success", "message": f"State reset for {client_id}"}


@app.websocket("/api/stream/call/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: str):
    await websocket.accept()
    print(f"[WebSocket] Connected client '{client_id}'")
    
    # Initialize / load state and run graph for first time to update UI with defaults
    current_state = run_workflow(client_id, clear=True)
    await websocket.send_json({
        "type": "state_update",
        "state": current_state
    })
    
    # Audio bytes buffer for accumulating raw chunks
    audio_buffer = bytearray()
    
    try:
        while True:
            # We can receive either JSON messages or binary frames
            message = await websocket.receive()
            
            if message.get("type") == "websocket.disconnect":
                print(f"[WebSocket] Client '{client_id}' disconnected gracefully.")
                break
                
            if "bytes" in message:
                # Binary frame - append to audio buffer
                binary_data = message["bytes"]
                audio_buffer.extend(binary_data)
                # Print debug statement periodically to verify stream is flowing
                if len(audio_buffer) % (1024 * 50) < 1024 * 5:
                    print(f"[WebSocket] Accumulated {len(audio_buffer)} bytes of audio data.")
                    
            elif "text" in message:
                # Text/JSON frame
                try:
                    payload = json.loads(message["text"])
                    msg_type = payload.get("type")
                    
                    if msg_type == "text_input":
                        # Direct text input for fallback injection
                        spoken_text = payload.get("text", "")
                        print(f"[WebSocket] User injected text: '{spoken_text}'")
                        
                        # Run state machine with new transcript
                        updated_state = run_workflow(client_id, transcript_add=spoken_text)
                        
                        # Send back updated state
                        await websocket.send_json({
                            "type": "state_update",
                            "state": updated_state
                        })
                        
                    elif msg_type == "end_of_speech":
                        print(f"[WebSocket] End of speech signal received. Buffer size: {len(audio_buffer)} bytes.")
                        if len(audio_buffer) > 0:
                            # Save audio buffer to a temp file
                            with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp_file:
                                tmp_file.write(audio_buffer)
                                tmp_path = tmp_file.name
                            
                            # Transcribe using WhisperX
                            transcriber = get_transcriber()
                            
                            # Note: whisperx load_audio will use ffmpeg to decode the webm file automatically
                            try:
                                import whisperx
                                audio_arr = whisperx.load_audio(tmp_path)
                                transcript = transcriber.transcribe(audio_arr, 16000)
                            except Exception as e:
                                print(f"[WebSocket] Failed to decode and transcribe audio: {e}")
                                transcript = ""
                                
                            # Clean up temp file
                            if os.path.exists(tmp_path):
                                os.remove(tmp_path)
                            
                            # Clear buffer
                            audio_buffer.clear()
                            
                            if transcript:
                                # Run graph with transcript
                                updated_state = run_workflow(client_id, transcript_add=transcript)
                                await websocket.send_json({
                                    "type": "state_update",
                                    "state": updated_state,
                                    "transcript": transcript
                                })
                            else:
                                await websocket.send_json({
                                    "type": "stt_failed",
                                    "message": "Could not extract speech from audio input."
                                })
                        else:
                            await websocket.send_json({
                                "type": "error",
                                "message": "No audio buffer accumulated."
                            })
                            
                    elif msg_type == "clear_transcript":
                        print(f"[WebSocket] Resetting transcript for {client_id}")
                        updated_state = run_workflow(client_id, clear=True)
                        await websocket.send_json({
                            "type": "state_update",
                            "state": updated_state
                        })
                        
                except json.JSONDecodeError:
                    print("[WebSocket] Failed to parse text frame as JSON.")
                    
    except WebSocketDisconnect:
        print(f"[WebSocket] Disconnected client '{client_id}'")
    except Exception as e:
        print(f"[WebSocket] Connection error: {e}")
