"""Data loading and preprocessing utilities."""

from __future__ import annotations
import pandas as pd
import numpy as np
from pathlib import Path
from rich.console import Console

console = Console()


def load_dataset(path: str) -> pd.DataFrame:
    """Load a CSV, Excel, or JSON file into a DataFrame."""
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".csv":
        df = pd.read_csv(path)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    elif ext == ".json":
        df = pd.read_json(path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")
    return df


def preprocess(df: pd.DataFrame) -> pd.DataFrame:
    """Light preprocessing: parse dates, strip strings, drop all-null cols."""
    # Drop completely empty columns
    df = df.dropna(axis=1, how="all")

    # Try to parse object columns as datetime
    for col in df.select_dtypes(include="object").columns:
        try:
            parsed = pd.to_datetime(df[col], infer_datetime_format=True)
            df[col] = parsed
        except Exception:
            df[col] = df[col].astype(str).str.strip()

    return df


def profile(df: pd.DataFrame) -> dict:
    """Return a compact data profile dict for Claude's context."""
    numeric_cols = df.select_dtypes(include=np.number).columns.tolist()
    categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    datetime_cols = df.select_dtypes(include=["datetime64"]).columns.tolist()

    col_info = []
    for col in df.columns:
        dtype = str(df[col].dtype)
        nulls = int(df[col].isna().sum())
        unique = int(df[col].nunique())
        info = {"name": col, "dtype": dtype, "nulls": nulls, "unique": unique}
        if col in numeric_cols:
            info["min"] = float(df[col].min())
            info["max"] = float(df[col].max())
            info["mean"] = round(float(df[col].mean()), 4)
        elif col in categorical_cols and unique <= 30:
            info["top_values"] = df[col].value_counts().head(5).to_dict()
        col_info.append(info)

    return {
        "rows": len(df),
        "cols": len(df.columns),
        "numeric_cols": numeric_cols,
        "categorical_cols": categorical_cols,
        "datetime_cols": datetime_cols,
        "columns": col_info,
        "sample": df.head(3).to_dict(orient="records"),
    }
