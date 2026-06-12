"""
executor.py — Secure Python code execution sandbox.
Runs agent-generated code in an isolated subprocess with timeout protection.
Returns stdout, stderr, and any saved plot paths.
"""

import subprocess
import sys
import os
import uuid
import pickle
import tempfile
import textwrap
import pandas as pd
from pathlib import Path

PLOTS_DIR = Path("exports/plots")
PLOTS_DIR.mkdir(parents=True, exist_ok=True)
TIMEOUT = 30  # seconds


def execute_code(code: str, df: pd.DataFrame) -> dict:
    """
    Execute agent-generated code against the provided dataframe.
    Returns: { stdout, stderr, plots, error }
    """
    session_id = str(uuid.uuid4())[:8]
    df_path = f"/tmp/df_{session_id}.pkl"
    plot_path = str(PLOTS_DIR / f"plot_{session_id}.png")

    # Serialize dataframe for subprocess
    with open(df_path, "wb") as f:
        pickle.dump(df, f)

    # Wrap user code with safe imports and df loading
    wrapped_code = textwrap.dedent(f"""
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
import pickle, warnings
warnings.filterwarnings('ignore')

# Load dataframe
with open("{df_path}", "rb") as f:
    df = pickle.load(f)

# Capture plot helper
_PLOT_PATH = "{plot_path}"
def save_plot():
    plt.tight_layout()
    plt.savefig(_PLOT_PATH, dpi=150, bbox_inches='tight')
    plt.close()

# ---- USER CODE ----
{code}
# ---- END CODE ----

# Auto-save if figure exists
if plt.get_fignums():
    save_plot()
""")

    script_path = f"/tmp/script_{session_id}.py"
    with open(script_path, "w") as f:
        f.write(wrapped_code)

    try:
        result = subprocess.run(
            [sys.executable, script_path],
            capture_output=True,
            text=True,
            timeout=TIMEOUT
        )
        stdout = result.stdout.strip()
        stderr = result.stderr.strip()
        plot = plot_path if os.path.exists(plot_path) else None
        error = None
        if result.returncode != 0:
            error = stderr
    except subprocess.TimeoutExpired:
        stdout = ""
        stderr = ""
        plot = None
        error = f"Code execution timed out after {TIMEOUT} seconds."
    finally:
        # Cleanup temp files
        for p in [df_path, script_path]:
            try:
                os.remove(p)
            except Exception:
                pass

    return {
        "stdout": stdout,
        "stderr": stderr,
        "plot": plot,
        "error": error
    }
