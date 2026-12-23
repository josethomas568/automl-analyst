"""
app.py — DS Architect Streamlit Frontend (v2 — clean rebuild)
"""
import streamlit as st
import requests
import os
import sys
from PIL import Image
import io

sys.path.insert(0, os.path.dirname(__file__))

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="DS Architect",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.main { background: #0f1117; }
[data-testid="stAppViewContainer"] { background: #0f1117; }
[data-testid="stHeader"] { background: #0f1117; }

.header-bar {
    background: linear-gradient(135deg, #1a1f2e 0%, #16213e 100%);
    border: 1px solid #2d3748;
    border-radius: 12px;
    padding: 20px 28px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    gap: 16px;
}
.header-title {
    font-size: 1.5rem;
    font-weight: 700;
    color: #e2e8f0;
    margin: 0;
}
.header-sub {
    font-size: 0.85rem;
    color: #718096;
    margin: 0;
}

.phase-bar {
    background: #1a1f2e;
    border: 1px solid #2d3748;
    border-radius: 10px;
    padding: 14px 20px;
    margin-bottom: 16px;
}
.phase-label {
    font-size: 0.75rem;
    font-weight: 600;
    color: #4299e1;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 8px;
}
.phase-steps {
    display: flex;
    gap: 6px;
}
.phase-step {
    flex: 1;
    height: 4px;
    border-radius: 2px;
    background: #2d3748;
}
.phase-step.active { background: #4299e1; }
.phase-step.done { background: #48bb78; }

.panel {
    background: #1a1f2e;
    border: 1px solid #2d3748;
    border-radius: 12px;
    padding: 0;
    height: calc(100vh - 200px);
    overflow: hidden;
    display: flex;
    flex-direction: column;
}
.panel-header {
    padding: 14px 20px;
    border-bottom: 1px solid #2d3748;
    font-size: 0.8rem;
    font-weight: 600;
    color: #a0aec0;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    background: #161b27;
    border-radius: 12px 12px 0 0;
}

.msg-user {
    background: #2d3748;
    border-radius: 12px 12px 4px 12px;
    padding: 10px 14px;
    margin: 6px 0 6px 40px;
    color: #e2e8f0;
    font-size: 0.88rem;
    line-height: 1.5;
}
.msg-agent {
    background: #1e2d40;
    border: 1px solid #2b4a6f;
    border-radius: 12px 12px 12px 4px;
    padding: 10px 14px;
    margin: 6px 40px 6px 0;
    color: #e2e8f0;
    font-size: 0.88rem;
    line-height: 1.5;
}
.msg-label {
    font-size: 0.7rem;
    font-weight: 600;
    color: #718096;
    margin-bottom: 4px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}

.qa-btn {
    background: #1e2d40 !important;
    border: 1px solid #2b4a6f !important;
    border-radius: 8px !important;
    color: #90cdf4 !important;
    font-size: 0.78rem !important;
    padding: 6px 10px !important;
    text-align: left !important;
    width: 100% !important;
    margin-bottom: 4px !important;
}

.upload-zone {
    background: #161b27;
    border: 2px dashed #2d3748;
    border-radius: 10px;
    padding: 24px;
    text-align: center;
    margin-bottom: 16px;
}
.upload-zone:hover { border-color: #4299e1; }

.stat-card {
    background: #161b27;
    border: 1px solid #2d3748;
    border-radius: 8px;
    padding: 12px 16px;
    text-align: center;
}
.stat-val {
    font-size: 1.4rem;
    font-weight: 700;
    color: #4299e1;
    font-family: 'JetBrains Mono', monospace;
}
.stat-label {
    font-size: 0.72rem;
    color: #718096;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}

.status-dot {
    display: inline-block;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    margin-right: 6px;
}
.status-dot.green { background: #48bb78; }
.status-dot.red { background: #fc8181; }

[data-testid="stChatInput"] textarea {
    background: #161b27 !important;
    border: 1px solid #2d3748 !important;
    border-radius: 10px !important;
    color: #e2e8f0 !important;
    font-family: 'Inter', sans-serif !important;
}
[data-testid="stChatInput"] textarea:focus {
    border-color: #4299e1 !important;
}

.stTabs [data-baseweb="tab-list"] {
    background: #161b27;
    border-radius: 8px;
    padding: 4px;
    gap: 2px;
}
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    color: #718096 !important;
    border-radius: 6px !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
    padding: 6px 14px !important;
}
.stTabs [aria-selected="true"] {
    background: #2d3748 !important;
    color: #e2e8f0 !important;
}

div[data-testid="stVerticalBlock"] { gap: 0.5rem; }
.block-container { padding: 1rem 1.5rem !important; }
</style>
""", unsafe_allow_html=True)

PHASE_NAMES = {
    1: "EDA", 2: "Cleaning & Feature Eng.",
    3: "Modeling", 4: "Business Report", 5: "Portfolio Export"
}

QUICK_ACTIONS = {
    1: ["Run full EDA — shape, dtypes, stats, nulls", "Plot distributions for all numeric columns",
        "Show correlation heatmap", "What are the top insights from this data?",
        "Approve EDA → move to Phase 2"],
    2: ["Fix nulls and duplicates, show what changed",
        "Encode categoricals + scale numerics", "Check for target leakage",
        "Approve cleaning → move to Phase 3"],
    3: ["Train baseline linear model + show metrics",
        "Train Random Forest and compare to baseline", "Train XGBoost — full model comparison table",
        "Approve models → generate business report"],
    4: ["Show feature importance chart",
        "Explain results in plain English for stakeholders",
        "Approve report → move to Phase 5"],
    5: ["Generate GitHub README", "Generate LinkedIn post", "Export full project summary"],
}

# ── Session Init ─────────────────────────────────────────
def init():
    if "ready" not in st.session_state:
        st.session_state.update({
            "api_url": API_URL, "messages": [], "phase": 1,
            "dataset_loaded": False, "latest_plots": [],
            "dataset_info": None, "target": None, "ready": False
        })
        try:
            r = requests.post(f"{API_URL}/session/create", timeout=5)
            r.raise_for_status()
            st.session_state.session_id = r.json()["session_id"]
            st.session_state.backend_ok = True
            st.session_state.ready = True
        except Exception:
            st.session_state.backend_ok = False
            st.session_state.ready = True

init()

# ── Header ───────────────────────────────────────────────
backend_status = st.session_state.get("backend_ok", False)
status_html = (
    '<span class="status-dot green"></span>Backend connected'
    if backend_status else
    '<span class="status-dot red"></span>Backend offline'
)
st.markdown(f"""
<div class="header-bar">
  <div>
    <div style="font-size:1.8rem">🧠</div>
  </div>
  <div style="flex:1">
    <div class="header-title">DS Architect</div>
    <div class="header-sub">Automated End-to-End Data Science Platform</div>
  </div>
  <div style="font-size:0.78rem;color:#718096">{status_html}</div>
</div>
""", unsafe_allow_html=True)

if not backend_status:
    st.error("Cannot reach backend. Run: `cd backend && source venv/bin/activate && uvicorn main:app --reload --port 8000`")
    st.stop()

# ── Phase Bar ────────────────────────────────────────────
phase = st.session_state.get("phase", 1)
steps_html = ""
for i in range(1, 6):
    cls = "done" if i < phase else ("active" if i == phase else "")
    steps_html += f'<div class="phase-step {cls}"></div>'
st.markdown(f"""
<div class="phase-bar">
  <div class="phase-label">Phase {phase} of 5 — {PHASE_NAMES.get(phase, '')}</div>
  <div class="phase-steps">{steps_html}</div>
</div>
""", unsafe_allow_html=True)

# ── Layout ───────────────────────────────────────────────
left, right = st.columns([1, 1], gap="medium")

# ════════════════════════════════════════════════════════
# LEFT — Upload + Chat
# ════════════════════════════════════════════════════════
with left:
    # Upload
    if not st.session_state.dataset_loaded:
        st.markdown('<div class="panel-header">📂 Upload Dataset</div>', unsafe_allow_html=True)
        f = st.file_uploader("CSV or Excel", type=["csv", "xlsx", "xls"], label_visibility="collapsed")
        if f:
            with st.spinner("Parsing..."):
                try:
                    r = requests.post(
                        f"{API_URL}/upload",
                        data={"session_id": st.session_state.session_id},
                        files={"file": (f.name, f.getvalue())},
                        timeout=30
                    )
                    r.raise_for_status()
                    info = r.json()
                    st.session_state.dataset_info = info
                    st.session_state.dataset_loaded = True
                    st.rerun()
                except Exception as e:
                    st.error(f"Upload failed: {e}")
    else:
        info = st.session_state.dataset_info
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(f'<div class="stat-card"><div class="stat-val">{info["rows"]:,}</div><div class="stat-label">Rows</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="stat-card"><div class="stat-val">{info["columns"]}</div><div class="stat-label">Columns</div></div>', unsafe_allow_html=True)
        with c3:
            missing_count = sum(1 for v in info["missing_values"].values() if v > 0)
            st.markdown(f'<div class="stat-card"><div class="stat-val">{missing_count}</div><div class="stat-label">Cols w/ Nulls</div></div>', unsafe_allow_html=True)

        if not st.session_state.target:
            tgt = st.selectbox("🎯 Target variable", ["(select)"] + info["column_names"])
            if tgt != "(select)":
                requests.post(f"{API_URL}/session/target", json={
                    "session_id": st.session_state.session_id, "target": tgt
                })
                st.session_state.target = tgt
                st.rerun()
        else:
            st.markdown(f"🎯 **Target:** `{st.session_state.target}`")

        if st.button("↩ New dataset", use_container_width=True):
            st.session_state.update({
                "dataset_loaded": False, "dataset_info": None, "target": None,
                "messages": [], "latest_plots": [], "phase": 1
            })
            st.rerun()

    st.divider()

    # Chat history
    chat_box = st.container(height=340)
    with chat_box:
        if not st.session_state.messages:
            st.markdown('<div style="color:#4a5568;font-size:0.85rem;text-align:center;padding:40px 0">Upload a dataset and select a target variable to begin.</div>', unsafe_allow_html=True)
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                for plot_url in msg.get("plots", []):
                    try:
                        img_r = requests.get(f"{API_URL}{plot_url}", timeout=10)
                        st.image(Image.open(io.BytesIO(img_r.content)), use_container_width=True)
                    except Exception:
                        pass

    # Quick actions
    if st.session_state.dataset_loaded:
        st.markdown('<div style="font-size:0.72rem;font-weight:600;color:#718096;text-transform:uppercase;letter-spacing:0.06em;margin:8px 0 6px">⚡ Quick Actions</div>', unsafe_allow_html=True)
        actions = QUICK_ACTIONS.get(phase, [])
        cols = st.columns(2)
        for i, action in enumerate(actions):
            if cols[i % 2].button(action, key=f"qa_{phase}_{i}", use_container_width=True):
                st.session_state._pending_msg = action

    # Chat input
    def send_message(message):
        if not st.session_state.dataset_loaded:
            st.warning("Upload a dataset first.")
            return
        st.session_state.messages.append({"role": "user", "content": message})
        with st.spinner("Agent thinking..."):
            try:
                r = requests.post(
                    f"{API_URL}/chat",
                    json={"session_id": st.session_state.session_id, "message": message},
                    timeout=180
                )
                r.raise_for_status()
                data = r.json()
                st.session_state.phase = data.get("phase", phase)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": data["text"],
                    "plots": data.get("plots", [])
                })
                if data.get("plots"):
                    st.session_state.latest_plots = data["plots"]
            except requests.exceptions.Timeout:
                st.error("Request timed out. The agent is still working — try a simpler question first.")
            except Exception as e:
                st.error(f"Error: {e}")
        st.rerun()

    if hasattr(st.session_state, "_pending_msg"):
        msg = st.session_state._pending_msg
        del st.session_state._pending_msg
        send_message(msg)

    if prompt := st.chat_input("Ask your data science agent...", disabled=not st.session_state.dataset_loaded):
        send_message(prompt)

# ════════════════════════════════════════════════════════
# RIGHT — Visualizations
# ════════════════════════════════════════════════════════
with right:
    tab1, tab2, tab3 = st.tabs(["📈 Plots", "🗂️ Data Preview", "🏆 Models"])

    with tab1:
        plots = st.session_state.get("latest_plots", [])
        if not plots:
            st.markdown('<div style="color:#4a5568;font-size:0.85rem;text-align:center;padding:60px 0">Charts generated by the agent appear here.</div>', unsafe_allow_html=True)
        else:
            for plot_url in reversed(plots):
                try:
                    img_r = requests.get(f"{API_URL}{plot_url}", timeout=10)
                    st.image(Image.open(io.BytesIO(img_r.content)), use_container_width=True)
                    st.markdown("---")
                except Exception:
                    st.warning(f"Could not load: {plot_url}")

    with tab2:
        info = st.session_state.get("dataset_info")
        if not info:
            st.info("Upload a dataset to see a preview.")
        else:
            st.markdown(f"**{info['filename']}** — {info['rows']:,} rows × {info['columns']} columns")
            missing = {k: v for k, v in info["missing_values"].items() if v > 0}
            if missing:
                st.markdown("**Missing Values**")
                st.dataframe(
                    [{"Column": k, "Missing": v, "%": f"{v/info['rows']*100:.1f}%"} for k, v in missing.items()],
                    use_container_width=True, hide_index=True
                )
            st.markdown("**Column Types**")
            st.dataframe(
                [{"Column": k, "Type": v} for k, v in info["dtypes"].items()],
                use_container_width=True, hide_index=True
            )
            st.markdown("**Preview (first 5 rows)**")
            st.dataframe(info["preview"], use_container_width=True, hide_index=True)

    with tab3:
        st.info("Model results will appear here after Phase 3 completes.")
