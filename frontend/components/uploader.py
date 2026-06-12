"""
components/uploader.py — File upload component for the DS Architect UI.
"""

import streamlit as st
import requests

API = st.session_state.get("api_url", "http://localhost:8000")


def render_uploader():
    st.markdown("### 📂 Upload Your Dataset")
    st.caption("Supports CSV and Excel (.xlsx) files")

    uploaded_file = st.file_uploader(
        "Drop your file here",
        type=["csv", "xlsx", "xls"],
        label_visibility="collapsed"
    )

    if uploaded_file and not st.session_state.get("dataset_loaded"):
        with st.spinner("Uploading and parsing dataset..."):
            try:
                resp = requests.post(
                    f"{API}/upload",
                    data={"session_id": st.session_state.session_id},
                    files={"file": (uploaded_file.name, uploaded_file.getvalue())}
                )
                resp.raise_for_status()
                info = resp.json()

                st.session_state.dataset_info = info
                st.session_state.dataset_loaded = True
                st.session_state.columns = info["column_names"]

                st.success(f"✅ Loaded **{info['filename']}** — {info['rows']:,} rows × {info['columns']} columns")

                # Target variable selector
                st.markdown("#### 🎯 Select Target Variable")
                target = st.selectbox(
                    "Which column are you trying to predict?",
                    options=["(select)"] + info["column_names"]
                )
                if target != "(select)":
                    set_resp = requests.post(f"{API}/session/target", json={
                        "session_id": st.session_state.session_id,
                        "target": target
                    })
                    if set_resp.ok:
                        st.session_state.target = target
                        st.success(f"Target set to: **{target}**")
                        st.rerun()

            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to backend. Make sure FastAPI is running on port 8000.")
            except Exception as e:
                st.error(f"Upload failed: {e}")

    elif st.session_state.get("dataset_loaded"):
        info = st.session_state.dataset_info
        st.success(f"✅ **{info['filename']}** — {info['rows']:,} rows × {info['columns']} columns")
        if st.session_state.get("target"):
            st.info(f"🎯 Target: **{st.session_state.target}**")

        if st.button("🔄 Upload New Dataset"):
            for key in ["dataset_loaded", "dataset_info", "target", "columns"]:
                st.session_state.pop(key, None)
            st.rerun()
