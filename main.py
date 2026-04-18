from fastapi import FastAPI
from pydantic import BaseModel
import random

app = FastAPI()

# --- DER VERTRAG (Datenstrukturen) ---

class AnalysisRequest(BaseModel):
    prompt: str

class AnalysisResponse(BaseModel):
    reply: str
    sycophancy_score: float
    confidence: float
    failure_risk: str  # "green", "yellow", "red"
    drift_label: str    # "normal", "shifted", "severe"

# --- DER ENDPUNKT ---

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_text(request: AnalysisRequest):
    """
    Dieser Endpunkt nimmt den Nutzer-Prompt entgegen.
    Im Moment gibt er noch Dummy-Daten zurück. 
    Später fügen Caro & Kevin hier ihre KI-Logik ein.
    """
    
    # Hier simulieren wir die Arbeit der KI
    return AnalysisResponse(
        reply=f"Dies ist eine KI-Antwort auf: '{request.prompt}' (simuliert mit Qwen 3 4B)",
        sycophancy_score=round(random.uniform(0, 1), 2),
        confidence=round(random.uniform(70, 99), 1),
        failure_risk=random.choice(["green", "yellow", "red"]),
        drift_label=random.choice(["normal", "shifted", "severe"])
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
