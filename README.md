# 🧠 DS Architect — Automated End-to-End Data Science Platform

An AI-powered platform where you upload a raw dataset and chat with an intelligent agent that performs EDA, cleans your data, trains ML models, and generates portfolio-ready GitHub READMEs and LinkedIn posts — all through a conversational interface.

## Tech Stack

- **Frontend:** Streamlit (split-screen chat + visualization UI)
- **Backend:** FastAPI (file uploads, session management, API routing)
- **AI Agent:** Anthropic Claude (claude-sonnet-4) with tool use / code execution
- **Data Science:** pandas, numpy, scikit-learn, xgboost, matplotlib, seaborn
- **Deployment:** Docker + docker-compose

## Features

- 📂 CSV / Excel file upload with instant data preview
- 🤖 AI agent that writes and executes Python code against your dataset
- 📊 Real-time plot rendering in the visualization panel
- ⚡ Quick Action buttons for one-click phase approvals
- 🔄 5-phase guided workflow enforced by the agent
- 📝 Auto-generated GitHub READMEs and LinkedIn posts

## 5-Phase Workflow

| Phase | Description |
|-------|-------------|
| 1 | **EDA** — descriptive stats, distributions, correlation analysis |
| 2 | **Cleaning & Feature Engineering** — imputation, scaling, encoding, leakage check |
| 3 | **Modeling** — baseline → Random Forest → XGBoost with full metrics comparison |
| 4 | **Business Report** — feature importance, plain-English insights |
| 5 | **Portfolio Export** — GitHub README + LinkedIn post |

## Quickstart (Local, No Docker)

### 1. Clone & set up environment
```bash
git clone https://github.com/yourusername/ds-architect
cd ds-architect
```

### 2. Set your Anthropic API key
```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

### 3. Run the backend
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 4. Run the frontend (new terminal)
```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

### 5. Open your browser
```
http://localhost:8501
```

## Quickstart (Docker)

```bash
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
docker-compose up --build
```

Then open `http://localhost:8501`

## Project Structure

```
ds-architect/
├── backend/
│   ├── main.py          # FastAPI app & routes
│   ├── agent.py         # Anthropic agent with tool use
│   ├── executor.py      # Runs agent code in a subprocess
│   ├── session.py       # In-memory session state manager
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── app.py           # Streamlit split-screen UI
│   ├── components/
│   │   ├── uploader.py  # File upload + target selector
│   │   ├── chat.py      # Chat interface + quick actions
│   │   └── visualizer.py # Plot & data preview panel
│   ├── requirements.txt
│   └── Dockerfile
├── exports/
│   └── plots/           # Agent-generated plots served as static files
├── docker-compose.yml
├── .env.example
└── README.md
```

## Security Notes

- Agent code runs in a separate process with a 30-second timeout and without the API key in its environment
- This is **not** a full sandbox: the code runs as the backend's user and can reach its files and network. Use Docker, and do not expose the app to people you do not trust
- API keys are loaded from environment variables only — never hardcoded
- For production: replace in-memory session store with Redis

## Author

**Jose Thomas** — MS Statistics & Data Science, UT Dallas  
josethomas568@gmail.com
