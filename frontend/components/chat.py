"""
components/chat.py — Chat interface component.
"""

import streamlit as st
import requests

API = st.session_state.get("api_url", "http://localhost:8000")

PHASE_LABELS = {
    1: "Phase 1 — EDA",
    2: "Phase 2 — Cleaning & Feature Engineering",
    3: "Phase 3 — Modeling & Evaluation",
    4: "Phase 4 — Business Report",
    5: "Phase 5 — Portfolio Export",
}

# Quick action buttons per phase
QUICK_ACTIONS = {
    1: [
        "Run full EDA on the dataset",
        "Show distribution plots for all numeric columns",
        "Show correlation heatmap",
        "Summarize missing values and data types",
    ],
    2: [
        "Approve EDA — move to Phase 2",
        "Apply median imputation for missing values",
        "Encode categorical columns and scale numeric features",
        "Check for target leakage",
    ],
    3: [
        "Approve cleaning — move to Phase 3",
        "Train baseline linear model",
        "Train Random Forest and compare to baseline",
        "Train XGBoost and show full model comparison table",
    ],
    4: [
        "Approve models — generate business report",
        "Show feature importance chart",
        "Explain results in plain English for stakeholders",
    ],
    5: [
        "Approve report — generate GitHub README",
        "Generate LinkedIn post",
        "Export full project summary",
    ],
}


def render_chat(visualizer_callback):
    phase = st.session_state.get("phase", 1)
    phase_label = PHASE_LABELS.get(phase, f"Phase {phase}")

    # Phase progress bar
    st.markdown(f"**{phase_label}**")
    st.progress(min(phase / 5, 1.0))

    # Chat history display
    chat_container = st.container(height=420)
    with chat_container:
        for msg in st.session_state.get("messages", []):
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("plots"):
                    for plot_url in msg["plots"]:
                        visualizer_callback(plot_url)

    # Quick action buttons
    st.markdown("**⚡ Quick Actions**")
    actions = QUICK_ACTIONS.get(phase, [])
    cols = st.columns(2)
    for i, action in enumerate(actions):
        if cols[i % 2].button(action, key=f"qa_{phase}_{i}", use_container_width=True):
            _send_message(action, visualizer_callback)

    # Manual chat input
    if prompt := st.chat_input("Ask your data science agent..."):
        _send_message(prompt, visualizer_callback)


def _send_message(message: str, visualizer_callback):
    if not st.session_state.get("dataset_loaded"):
        st.warning("Please upload a dataset first.")
        return

    # Add user message to history
    st.session_state.messages.append({"role": "user", "content": message})

    with st.spinner("Agent is thinking..."):
        try:
            resp = requests.post(
                f"{st.session_state.api_url}/chat",
                json={"session_id": st.session_state.session_id, "message": message},
                timeout=120
            )
            resp.raise_for_status()
            data = resp.json()

            st.session_state.phase = data.get("phase", st.session_state.get("phase", 1))
            agent_msg = {
                "role": "assistant",
                "content": data["text"],
                "plots": data.get("plots", [])
            }
            st.session_state.messages.append(agent_msg)

            # Push latest plot to visualizer panel
            if data.get("plots"):
                st.session_state.latest_plots = data["plots"]

        except requests.exceptions.ConnectionError:
            st.error("❌ Cannot connect to backend.")
        except Exception as e:
            st.error(f"Error: {e}")

    st.rerun()
