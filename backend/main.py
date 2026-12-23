"""
main.py — FastAPI backend for the DS Architect platform.
Handles file uploads, session management, and chat routing.
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import pandas as pd
import io
import json
import os
from pathlib import Path

from session import create_session, get_session, get_df, update_session, delete_session
from agent import chat

app = FastAPI(title="DS Architect API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated plots as static files
PLOTS_DIR = Path("exports/plots")
PLOTS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/plots", StaticFiles(directory=str(PLOTS_DIR)), name="plots")


# ── Models ──────────────────────────────────────────────

class ChatRequest(BaseModel):
    session_id: str
    message: str

class SessionResponse(BaseModel):
    session_id: str

class TargetRequest(BaseModel):
    session_id: str
    target: str


# ── Routes ──────────────────────────────────────────────

@app.get("/")
def root():
    return {"status": "DS Architect API is running"}


@app.post("/session/create", response_model=SessionResponse)
def create_new_session():
    """Create a new user session."""
    sid = create_session()
    return {"session_id": sid}


@app.post("/upload")
async def upload_dataset(
    session_id: str = Form(...),
    file: UploadFile = File(...)
):
    """Upload CSV or Excel dataset and attach it to the session."""
    s = get_session(session_id)
    if not s:
        raise HTTPException(status_code=404, detail="Session not found")

    content = await file.read()
    filename = file.filename or "dataset"

    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        elif filename.endswith((".xlsx", ".xls")):
            df = pd.read_excel(io.BytesIO(content))
        else:
            raise HTTPException(status_code=400, detail="Only CSV and Excel files are supported.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not parse file: {str(e)}")

    df.columns = df.columns.map(str)
    # A new upload starts over: drop the previous dataset's cleaned copy and chat.
    update_session(session_id, df=df, df_clean=None, filename=filename, phase=1,
                   target=None, history=[], model_results={})

    # Return basic dataset info
    info = {
        "filename": filename,
        "rows": len(df),
        "columns": len(df.columns),
        "column_names": list(df.columns),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values": df.isnull().sum().to_dict(),
        "preview": json.loads(df.head(5).to_json(orient="records", date_format="iso")),
    }
    return info


@app.post("/session/target")
def set_target(req: TargetRequest):
    """Set the target variable for modeling."""
    s = get_session(req.session_id)
    if not s:
        raise HTTPException(status_code=404, detail="Session not found")
    df = get_df(req.session_id)
    if df is not None and req.target not in df.columns:
        raise HTTPException(status_code=400, detail=f"Column '{req.target}' not found in dataset.")
    update_session(req.session_id, target=req.target)
    return {"status": "Target set", "target": req.target}


@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    """Main chat endpoint — routes message to agent."""
    s = get_session(req.session_id)
    if not s:
        raise HTTPException(status_code=404, detail="Session not found")

    result = chat(req.session_id, req.message)

    # Convert absolute plot paths to URLs
    plot_urls = []
    for p in result.get("plots", []):
        filename = os.path.basename(p)
        plot_urls.append(f"/plots/{filename}")

    return {
        "text": result["text"],
        "plots": plot_urls,
        "phase": s.get("phase", 1)
    }


@app.get("/session/{session_id}/info")
def session_info(session_id: str):
    """Get current session state."""
    s = get_session(session_id)
    if not s:
        raise HTTPException(status_code=404, detail="Session not found")
    df = get_df(session_id)
    return {
        "phase": s.get("phase", 1),
        "filename": s.get("filename"),
        "target": s.get("target"),
        "has_dataset": df is not None,
        "shape": list(df.shape) if df is not None else None,
        "model_results": s.get("model_results", {}),
    }


@app.delete("/session/{session_id}")
def end_session(session_id: str):
    """Clean up session."""
    delete_session(session_id)
    return {"status": "Session deleted"}
