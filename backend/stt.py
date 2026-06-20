import os
import tempfile
import soundfile as sf
import numpy as np

# Try to import torch and whisperx for local STT
HAS_WHISPER = False
try:
    import torch
    import whisperx
    HAS_WHISPER = True
    print("[STT] Successfully imported WhisperX and PyTorch.")
except ImportError:
    print("[STT] WhisperX or PyTorch not installed. Running in simulation fallback mode.")

class WhisperXTranscriber:
    def __init__(self, model_name="tiny"):
        self.model = None
        self.align_model = None
        self.metadata = None
        self.device = "cpu"
        self.compute_type = "float32"
        self.model_name = model_name
        
        if HAS_WHISPER:
            try:
                # Use Apple Silicon GPU (MPS) if available, otherwise CPU
                if torch.backends.mps.is_available():
                    self.device = "mps"
                    # MPS works best with float32 or float16 (depending on PyTorch version)
                    self.compute_type = "float32"
                    print("[STT] Using Apple Silicon (MPS) for hardware acceleration.")
                elif torch.cuda.is_available():
                    self.device = "cuda"
                    self.compute_type = "float16"
                    print("[STT] Using CUDA GPU for hardware acceleration.")
                else:
                    self.device = "cpu"
                    self.compute_type = "int8"
                    print("[STT] Using CPU for transcription.")
                
                print(f"[STT] Loading WhisperX model '{self.model_name}'...")
                self.model = whisperx.load_model(
                    self.model_name, 
                    device=self.device, 
                    compute_type=self.compute_type
                )
                print("[STT] WhisperX model loaded successfully.")
            except Exception as e:
                print(f"[STT] Error loading WhisperX model: {e}. Falling back to simulation mode.")
                self.model = None

    def transcribe(self, audio_data: np.ndarray, sample_rate: int) -> str:
        """
        Transcribes the given numpy audio array (1D float32, normalized)
        """
        if not HAS_WHISPER or self.model is None:
            # Fallback mock transcriber
            print(f"[STT Simulation] Received {len(audio_data)} audio samples at {sample_rate}Hz.")
            return ""

        try:
            # Write to a temporary WAV file as WhisperX loading function prefers file paths
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
                tmp_path = tmp_file.name
            
            # Write numpy array to WAV file
            sf.write(tmp_path, audio_data, sample_rate)
            
            # Load audio using WhisperX utility
            audio = whisperx.load_audio(tmp_path)
            
            # Perform transcription
            result = self.model.transcribe(audio, batch_size=1)
            segments = result.get("segments", [])
            
            # Cleanup temp file
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
                
            transcript = " ".join([seg["text"] for seg in segments]).strip()
            print(f"[STT] Transcribed: '{transcript}'")
            return transcript
            
        except Exception as e:
            print(f"[STT] Error during WhisperX transcription: {e}")
            return ""

# Initialize global transcriber instance
transcriber = None

def get_transcriber():
    global transcriber
    if transcriber is None:
        transcriber = WhisperXTranscriber()
    return transcriber
