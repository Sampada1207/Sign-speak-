from fastapi import FastAPI
from pydantic import BaseModel
from typing import List

app = FastAPI(title="SignSpeak++ API")

class GlossRequest(BaseModel):
    text: str

class GlossResponse(BaseModel):
    glosses: List[str]

@app.get("/health")
def health():
    return {"status": "healthy", "service": "SignSpeak++ API"}

@app.post("/gloss", response_model=GlossResponse)
def gloss_text(req: GlossRequest):
    """Convert text to sign glosses"""
    words = [w.strip(".,!?").lower() for w in req.text.split() if w.strip()]
    glosses = [w.upper() for w in words]
    return GlossResponse(glosses=glosses)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)