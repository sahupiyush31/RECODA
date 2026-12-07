import os
import re
import math
from typing import Optional, Any, Dict, List
import pandas as pd
import numpy as np

def _read_key_from_env_file(path: str, target_vars: List[str]) -> Optional[str]:
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() in target_vars:
                    val = v.strip().strip('"').strip("'")
                    if val and not val.lower().startswith("your_"):
                        return val
    except Exception:
        pass
    return None


def get_api_key() -> Optional[str]:
    """
    Loads the AI API key from environment variables first, then local .env files.
    """
    target_vars = ["GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY"]

    for env_var in target_vars:
        val = os.environ.get(env_var)
        if val and val.strip():
            return val.strip()

    backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    datafix_dir = os.path.dirname(backend_dir)
    repo_root = os.path.dirname(datafix_dir)
    for env_path in [
        os.path.join(repo_root, ".env"),
        os.path.join(datafix_dir, ".env"),
        os.path.join(backend_dir, ".env"),
        os.path.abspath(".env"),
    ]:
        val = _read_key_from_env_file(env_path, target_vars)
        if val:
            return val

    return None

def generate_serial(index: int) -> str:
    """Generates a stable DataFix serial number scoped to record index: DFX-000001, etc."""
    return f"DFX-{index + 1:06d}"

def clean_record_for_json(record: Dict[str, Any]) -> Dict[str, Any]:
    """Ensures NaN, NaT, None, Inf are converted to None or clean strings for JSON serialization."""
    cleaned = {}
    for k, v in record.items():
        try:
            is_na = pd.isna(v)
            # pd.isna on a list/array returns an array; treat as not-NA in that case
            if isinstance(is_na, (bool, np.bool_)):
                if is_na or v is None:
                    cleaned[k] = None
                    continue
        except (TypeError, ValueError):
            pass
        if v is None:
            cleaned[k] = None
        elif isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
            cleaned[k] = None
        elif isinstance(v, (pd.Timestamp, np.datetime64)):
            cleaned[k] = str(v)
        else:
            cleaned[k] = v
    return cleaned

def clean_df_for_json(df: pd.DataFrame) -> List[Dict[str, Any]]:
    records = df.to_dict(orient="records")
    return [clean_record_for_json(r) for r in records]
