"""
session.py — In-memory session state manager.
Stores uploaded dataframe, target variable, phase, and chat history per session.
"""

from typing import Optional
import pandas as pd
import uuid

# Global session store (use Redis in production)
_sessions: dict = {}


def create_session() -> str:
    session_id = str(uuid.uuid4())
    _sessions[session_id] = {
        "df": None,
        "df_clean": None,
        "filename": None,
        "target": None,
        "phase": 1,
        "history": [],
        "plots": [],
        "model_results": {},
        "feature_cols": [],
    }
    return session_id


def get_session(session_id: str) -> Optional[dict]:
    return _sessions.get(session_id)


def update_session(session_id: str, **kwargs):
    if session_id in _sessions:
        _sessions[session_id].update(kwargs)


def append_history(session_id: str, role: str, content: str):
    if session_id in _sessions:
        _sessions[session_id]["history"].append({"role": role, "content": content})


def get_history(session_id: str) -> list:
    s = _sessions.get(session_id, {})
    return s.get("history", [])


def get_df(session_id: str) -> Optional[pd.DataFrame]:
    """The working dataframe: the cleaned one if there is one, else the upload."""
    s = _sessions.get(session_id)
    if not s:
        return None
    return s["df_clean"] if s.get("df_clean") is not None else s.get("df")


def delete_session(session_id: str):
    _sessions.pop(session_id, None)
