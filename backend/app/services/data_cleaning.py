import io
import re
from pathlib import Path
from typing import Optional, Tuple, Union

import pandas as pd


def normalize_column_name(col: str) -> str:
    """Normalize column header to lowercase snake_case."""
    cleaned = str(col).strip().lower()
    cleaned = re.sub(r"[\s\-]+", "_", cleaned)
    cleaned = re.sub(r"[^a-z0-9_]", "", cleaned)
    return cleaned


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of DataFrame with normalized column names."""
    result = df.copy()
    result.columns = [normalize_column_name(c) for c in result.columns]
    return result


def load_csv_safely(
    source: Union[bytes, Path, str],
) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
    """Load CSV into a DataFrame while safely catching malformed or empty files."""
    try:
        if isinstance(source, bytes):
            if not source.strip():
                return None, "CSV file is empty."
            try:
                text = source.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = source.decode("latin-1")
            df = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)
        else:
            path = Path(source)
            if not path.exists() or path.stat().st_size == 0:
                return None, "CSV file is missing or empty."
            df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except pd.errors.EmptyDataError:
        return None, "CSV file contains no parseable data."
    except pd.errors.ParserError as exc:
        return None, f"Malformed CSV structure: {exc}"
    except Exception as exc:
        return None, f"Unable to parse CSV file: {exc}"

    if df.empty and len(df.columns) == 0:
        return None, "CSV file contains no columns or rows."

    df = normalize_columns(df)
    return df, None


def clean_string_series(series: pd.Series) -> pd.Series:
    """Strip whitespace and normalize blank/null-like string tokens to None."""
    cleaned = series.astype(str).str.strip()
    null_tokens = {"", "nan", "none", "null", "na", "n/a"}
    mask = cleaned.str.lower().isin(null_tokens)
    return cleaned.mask(mask, other=pd.NA)


def parse_numeric_series(series: pd.Series) -> pd.Series:
    """Convert trimmed string series to numeric values, coercing invalid values to NaN."""
    cleaned = clean_string_series(series)
    return pd.to_numeric(cleaned, errors="coerce")


def parse_date_series(series: pd.Series) -> pd.Series:
    """Parse date strings strictly into pandas datetime64, coercing invalid dates to NaT."""
    cleaned = clean_string_series(series)
    return pd.to_datetime(cleaned, errors="coerce", format="mixed")
