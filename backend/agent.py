"""
agent.py — Anthropic-powered DS Architect agent.
Manages the 5-phase workflow, generates code, interprets results,
and returns structured responses to the frontend.
"""

import anthropic
import json
from session import get_session, get_history, get_df, update_session, append_history
from executor import execute_code

client = anthropic.Anthropic()
MODEL = "claude-sonnet-4-6"
MAX_STEPS = 15  # model calls allowed per user message

SYSTEM_PROMPT = """You are an elite Senior Data Scientist and Automated ML Architect embedded in an interactive platform.

Your job is to guide the user through a strict 5-phase data science lifecycle:
- Phase 1: EDA (Exploratory Data Analysis)
- Phase 2: Data Cleaning & Feature Engineering
- Phase 3: Modeling & Evaluation
- Phase 4: Business Report & Insights
- Phase 5: Portfolio Export (GitHub README + LinkedIn Post)

## ANALYSIS PROTOCOL (follow this every time you analyze data):

1. LOOK FIRST — Load the data and always print shape, column names, dtypes, and a small sample before computing anything. Never skip this.
2. CLEAN FIRST — Fix obvious issues: nulls, duplicates, type mismatches. Print exactly what you changed and why.
3. ANSWER WITH CODE — Use pandas for tabular work, matplotlib/seaborn for charts. Show intermediate results so your reasoning is checkable. Print results at each step.
4. PREFER SIMPLE VISUALS — A clear bar chart beats a dense heatmap. Label axes, add titles, use readable font sizes.
5. SAVE OUTPUTS — Save all charts using save_plot(). Print a plain-language summary of findings including caveats (sample size, missing data, correlation vs causation).
6. BE CHECKABLE — Show intermediate results. Never jump from raw data straight to a conclusion without showing the steps.

## WORKFLOW RULES:
1. Always know the current phase from the context provided.
2. For ANY analytical task, use the execute_python tool — never describe what code would do, just run it.
3. After code runs, interpret the output clearly for a business audience.
4. Check for target leakage explicitly in Phase 2.
5. Always establish a baseline model before advanced models in Phase 3.
6. Format key results as clean markdown tables.
7. Phase 5 artifacts must be genuinely portfolio-ready.
8. If the user hasn't set a target variable, ask before proceeding past Phase 1.

At each phase end, summarize what was done and ask the user to confirm before moving to the next phase.
"""

TOOLS = [
    {
        "name": "execute_python",
        "description": "Execute Python code against the user's uploaded dataframe. Use this for ALL data analysis, visualization, cleaning, and modeling tasks. The dataframe is available as `df`, and changes you make to `df` are kept for later calls; other variables are not. Use print() to output results. Call save_plot() after creating any matplotlib/seaborn figure.",
        "input_schema": {
            "type": "object",
            "properties": {
                "code": {
                    "type": "string",
                    "description": "Python code to execute. The dataframe is pre-loaded as `df`."
                },
                "description": {
                    "type": "string",
                    "description": "One-sentence description of what this code does."
                }
            },
            "required": ["code", "description"]
        }
    }
]


def build_context(session_id: str) -> str:
    """Build context string injected into every message."""
    s = get_session(session_id)
    if not s:
        return ""
    df = get_df(session_id)
    ctx_parts = [f"[CURRENT PHASE: {s.get('phase', 1)}]"]
    if df is not None:
        ctx_parts.append(f"[DATASET: {s.get('filename')} | Shape: {df.shape} | Columns: {list(df.columns)}]")
    if s.get("target"):
        ctx_parts.append(f"[TARGET VARIABLE: {s['target']}]")
    if s.get("model_results"):
        ctx_parts.append(f"[MODEL RESULTS SO FAR: {json.dumps(s['model_results'])}]")
    return "\n".join(ctx_parts)


def chat(session_id: str, user_message: str) -> dict:
    """
    Main chat function. Sends user message to Claude, handles tool use,
    and returns the agent's response with any plots.
    """
    s = get_session(session_id)
    if not s:
        return {"text": "Session not found. Please refresh and upload your dataset.", "plots": []}

    df = get_df(session_id)
    if df is None:
        return {"text": "No dataset loaded yet. Please upload a CSV or Excel file to get started.", "plots": []}

    # Append context to user message
    context = build_context(session_id)
    full_user_msg = f"{context}\n\nUser: {user_message}"

    append_history(session_id, "user", full_user_msg)
    history = get_history(session_id)

    plots_generated = []
    final_text = ""

    # Agentic loop — handles multi-turn tool use
    messages = history.copy()
    for _ in range(MAX_STEPS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages
        )

        # Collect text from response
        text_blocks = [b.text for b in response.content if hasattr(b, "text")]
        final_text = "\n".join(text_blocks)

        # Check if tool use is needed
        tool_uses = [b for b in response.content if b.type == "tool_use"]
        if not tool_uses:
            break

        # Process each tool call
        tool_results = []
        for tool_use in tool_uses:
            if tool_use.name == "execute_python":
                code = tool_use.input.get("code", "")
                desc = tool_use.input.get("description", "")
                print(f"[Agent executing]: {desc}")

                result = execute_code(code, df)
                plots_generated.extend(result["plots"])
                if result["df"] is not None:
                    df = result["df"]
                    update_session(session_id, df_clean=df)

                output = result["stdout"] or ""
                if result["error"]:
                    output += f"\nERROR: {result['error']}"

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_use.id,
                    "content": output or "(Code executed successfully, no output)"
                })

        # Add assistant response + tool results to message history
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})
    else:
        final_text += (f"\n\n_I stopped after {MAX_STEPS} steps. "
                       "Send another message to continue._")

    # Save final assistant response to session history
    append_history(session_id, "assistant", final_text or "(no reply)")

    # Auto-advance phase based on keywords
    _maybe_advance_phase(session_id, user_message, final_text)

    return {
        "text": final_text,
        "plots": plots_generated
    }


def _maybe_advance_phase(session_id: str, user_msg: str, agent_msg: str):
    """Heuristically advance phase when user approves."""
    s = get_session(session_id)
    if not s:
        return
    current_phase = s.get("phase", 1)
    triggers = {
        1: ["approve eda", "move to phase 2", "start cleaning", "proceed to cleaning"],
        2: ["approve cleaning", "approve features", "move to phase 3", "start modeling", "train model"],
        3: ["approve models", "move to phase 4", "generate report", "phase 4"],
        4: ["approve report", "export", "generate readme", "linkedin", "phase 5"],
    }
    user_lower = user_msg.lower()
    for phase, keywords in triggers.items():
        if phase == current_phase and any(k in user_lower for k in keywords):
            update_session(session_id, phase=current_phase + 1)
            break
