# DS Architect

Upload a dataset and chat with an AI agent that explores it, cleans it, trains models and writes a report. The agent writes and runs its own Python code, and you approve each phase before the next one starts.

## The five phases

| Phase | What the agent does |
|---|---|
| 1. Explore | Summary statistics, distributions, correlations |
| 2. Clean | Missing values, scaling, encoding, a check for leakage |
| 3. Model | A simple baseline first, then random forest and XGBoost |
| 4. Report | Feature importance and findings in plain English |
| 5. Export | A draft README and a draft LinkedIn post |

## How it works

- **Interface:** Streamlit, with the chat on one side and the charts and data on the other.
- **Backend:** FastAPI, for uploads, sessions and the chat.
- **Agent:** Claude, with a tool that runs Python on your data and returns the output and charts.

```
backend/    main.py (API), agent.py (agent and phases), executor.py (runs the code), session.py
frontend/   app.py, components/ (chat, upload, charts)
```

## Run it

You need an [Anthropic API key](https://console.anthropic.com).

```bash
git clone https://github.com/josethomas568/automl-analyst
cd automl-analyst
cp .env.example .env        # add your ANTHROPIC_API_KEY
docker-compose up --build
```

Then open http://localhost:8501.

Without Docker, start each part in its own terminal:

```bash
cd backend && pip install -r requirements.txt && uvicorn main:app --reload --port 8000
cd frontend && pip install -r requirements.txt && streamlit run app.py
```

## Safety and limits

- **Run it only on your own computer, with data that you trust.** The agent's code runs in a separate process with a 30-second limit, but it is not a full sandbox. It can read the files that the backend can read.
- The API accepts requests from any website and has no login, so do not put it on the public internet.
- Sessions are in memory and are lost when the backend restarts.
- Check the agent's results before you use them. There is no automatic test of its conclusions.
