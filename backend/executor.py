"""
executor.py — Runs agent-generated Python in a separate process with a timeout.

This is process isolation, not a security sandbox: the code runs as the same OS
user as the backend, so it can still read files and use the network. The
Anthropic key is removed from its environment. Run the backend in Docker (or a
real sandbox) if people you do not trust can use it.
"""

import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

import pandas as pd

PLOTS_DIR = Path("exports/plots").resolve()
PLOTS_DIR.mkdir(parents=True, exist_ok=True)
TIMEOUT = 30  # seconds

PRELUDE = """
import warnings
warnings.filterwarnings('ignore')
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import (mean_squared_error, r2_score, mean_absolute_error,
                             accuracy_score, f1_score, roc_auc_score,
                             classification_report)
import xgboost as xgb

df = pd.read_pickle(_DF_IN)
_plot_count = 0

def save_plot():
    global _plot_count
    plt.tight_layout()
    plt.savefig(f"{_PLOT_PREFIX}_{_plot_count}.png", dpi=150, bbox_inches='tight')
    plt.close()
    _plot_count += 1
"""

# Runs after the agent's code: keep open figures, then hand `df` back.
EPILOGUE = """
while plt.get_fignums():
    save_plot()
if isinstance(df, pd.DataFrame):
    try:
        df.to_parquet(_DF_OUT)
    except Exception as _e:
        print(f"[warning] changes to df were NOT kept for the next step: {_e}")
"""


def _child_env() -> dict:
    """The parent's environment without credentials."""
    secret = ("KEY", "TOKEN", "SECRET", "PASSWORD")
    return {k: v for k, v in os.environ.items()
            if not any(word in k.upper() for word in secret)}


def execute_code(code: str, df: pd.DataFrame) -> dict:
    """
    Run code with `df` loaded.
    Returns { stdout, stderr, plots, error, df }. `df` is the dataframe as the
    code left it, or None if the code failed or the dataframe can't be saved.
    """
    run_id = uuid.uuid4().hex
    prefix = PLOTS_DIR / f"plot_{run_id}"
    stdout = stderr = ""
    error = None
    new_df = None

    with tempfile.TemporaryDirectory(prefix="ds_architect_") as tmp:
        df_in, df_out = Path(tmp, "in.pkl"), Path(tmp, "out.parquet")
        script = Path(tmp, "script.py")
        df.to_pickle(df_in)
        header = (f"_DF_IN = {str(df_in)!r}\n_DF_OUT = {str(df_out)!r}\n"
                  f"_PLOT_PREFIX = {str(prefix)!r}\n")
        script.write_text(f"{header}{PRELUDE}\n{code}\n{EPILOGUE}", encoding="utf-8")

        try:
            result = subprocess.run(
                [sys.executable, str(script)], capture_output=True, text=True,
                timeout=TIMEOUT, cwd=tmp, env=_child_env(),
            )
            stdout, stderr = result.stdout.strip(), result.stderr.strip()
            if result.returncode != 0:
                error = stderr or f"Exited with code {result.returncode}"
            elif df_out.exists():
                new_df = pd.read_parquet(df_out)
        except subprocess.TimeoutExpired:
            error = f"Code execution timed out after {TIMEOUT} seconds."

    plots = sorted(PLOTS_DIR.glob(f"{prefix.name}_*.png"),
                   key=lambda p: int(p.stem.rsplit("_", 1)[1]))
    return {"stdout": stdout, "stderr": stderr, "plots": [str(p) for p in plots],
            "error": error, "df": new_df}
