"""Backend tests; no API key or network needed.  Run: pip install pytest httpx && pytest"""
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
os.environ["ANTHROPIC_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient  # noqa: E402

import agent  # noqa: E402
import executor  # noqa: E402
import main  # noqa: E402
import session  # noqa: E402


@pytest.fixture(autouse=True)
def plots_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(executor, "PLOTS_DIR", tmp_path)


@pytest.fixture
def api():
    client = TestClient(main.app)
    client.sid = client.post("/session/create").json()["session_id"]
    return client


def upload(api, body=b"x,y\n1,2\n,3\n4,5\n", name="a.csv"):
    return api.post("/upload", data={"session_id": api.sid}, files={"file": (name, body)})


def script(monkeypatch, *turns):
    """Make the model reply with these turns: a str is text, a list is code to run."""
    replies = iter(turns)

    def create(**_):
        turn = next(replies)
        if isinstance(turn, str):
            content = [SimpleNamespace(type="text", text=turn)]
        else:
            content = [SimpleNamespace(type="tool_use", id=f"t{i}", name="execute_python",
                                       input={"code": c, "description": "test"})
                       for i, c in enumerate(turn)]
        return SimpleNamespace(content=content, stop_reason="end_turn")

    monkeypatch.setattr(agent, "client", SimpleNamespace(messages=SimpleNamespace(create=create)))


def test_upload_with_blank_cells(api):
    r = upload(api)
    assert r.status_code == 200
    assert r.json()["preview"][1]["x"] is None


def test_unsupported_file_type_message(api):
    r = upload(api, name="a.txt")
    assert r.status_code == 400 and r.json()["detail"].startswith("Only CSV")


def test_cleaning_is_kept_for_later_steps_and_messages(api, monkeypatch):
    upload(api)
    script(monkeypatch, ["df = df.dropna()", "assert len(df) == 2"], "cleaned", "second")
    assert api.post("/chat", json={"session_id": api.sid, "message": "clean"}).json()["text"] == "cleaned"
    assert len(session.get_df(api.sid)) == 2
    assert api.post("/chat", json={"session_id": api.sid, "message": "again"}).status_code == 200
    assert api.get(f"/session/{api.sid}/info").json()["shape"] == [2, 2]


def test_new_upload_replaces_cleaned_data_and_history(api, monkeypatch):
    upload(api)
    script(monkeypatch, ["df = df.dropna()"], "done")
    api.post("/chat", json={"session_id": api.sid, "message": "clean"})
    upload(api, b"z\n1\n")
    assert list(session.get_df(api.sid).columns) == ["z"]
    assert session.get_history(api.sid) == []


def test_agent_stops_after_the_step_limit(api, monkeypatch):
    upload(api)
    monkeypatch.setattr(agent, "MAX_STEPS", 2)
    script(monkeypatch, ["print(1)"], ["print(2)"])
    r = api.post("/chat", json={"session_id": api.sid, "message": "loop"})
    assert "stopped after 2 steps" in r.json()["text"]


def test_every_plot_is_returned():
    r = executor.execute_code("for i in range(3):\n    plt.plot([i, 1])\n    save_plot()",
                              pd.DataFrame({"x": [1]}))
    assert r["error"] is None and len(r["plots"]) == 3


def test_api_key_is_hidden_from_agent_code():
    r = executor.execute_code("import os; print(os.environ.get('ANTHROPIC_API_KEY'))",
                              pd.DataFrame({"x": [1]}))
    assert r["stdout"] == "None"


def test_failed_code_does_not_change_the_data():
    r = executor.execute_code("df = df.head(0)\nraise ValueError('boom')", pd.DataFrame({"x": [1]}))
    assert "boom" in r["error"] and r["df"] is None
