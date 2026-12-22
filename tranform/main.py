import pandas as pd
from extract.main import station_config
from typing import Optional, List, Dict, Set, Tuple
from tranform.schema import rename_to_api_schema, rename_to_english, apply_categorical_mappings, order_column

def convert_to_date(df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
    """Convert specified columns to pandas datetime type"""
    df = df.copy()

    for col in columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce").dt.normalize()
    return df


def convert_to_numeric(df: pd.DataFrame, columns: List[str]) -> pd.DataFrame:
    """Convert specified columns to numeric (float) type. """
    df = df.copy()
    for col in columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def auto_convert_coolumns(df: pd.DataFrame) -> pd.DataFrame:
    """Auto-detect and convert datetime and numeric columns to the correct type"""
    datatime_cols = []
    numeric_cols = []

    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            continue
        if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_extension_array_dtype(df[col]):
            sample = df[col].dropna().head(10)
            if len(sample) == 0:
                continue

            try:
                pd.to_datetime(sample, errors="raise", format="mixed")
                datatime_cols.append(col)
                continue
            except (ValueError, TypeError):
                pass

            try:
                pd.to_numeric(sample, errors='raise')
                numeric_cols.append(col)
                continue
            except (ValueError, TypeError):
                pass

    df = convert_to_date(df, datatime_cols)
    df = convert_to_numeric(df, numeric_cols)
    return df


def flood_alert(df: pd.DataFrame) -> pd.DataFrame:
    """Add a computed columns based on raw data"""
    df = df.copy()

    if "water_level_mm" in df.columns:
        df["flood_alert"] = df["water_level_mm"] > station_config.flood_thresoshold_mm

    return df


def create_dedup_key(df: pd.DataFrame) -> pd.DataFrame:
    """Create unique deduplication key from station, day, and water level value.

    Key format: "station_code_YYYY-MM-DD_value"
    Example: "F700000109_2024-01-15_5800.0"
    """
    parts = []
    
    if "code_station" in df.columns:
        parts.append(df["code_station"].astype(str))


    if "date_obs_elab" in df.columns:
        parts.append(df["date_obs_elabs"].dt.strftime("%Y-%m-%d"))


    if "resultat_obs_elab" in df.columns:
        parts.append(df["resultat_obs_elab"].astype(str))


    if not parts:
        return pd.Series(index=df, dtype="object")

    return pd.Series(
        ["_".join(row) for row in zip(*parts)], index=df.index
    )



def remove_duplicates(existing: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    """Remove rows from 'new' that already exist in 'existing'."""
    #  Short-circuit: if either is empty, no work to do
    if existing.empty or new.empty:
        return new.copy()


    # Parse types on both sides for a fair comparison
    existing_std = auto_convert_coolumns(existing)
    new_std = auto_convert_coolumns(new)

    # Build the keys
    existing_keys = set(create_dedup_key(existing_std).dropna())
    new_keys = create_dedup_key(new_std)

    # Boolean mask: True where the new row is genuinely new
    mask = ~new_keys .isin(existing_keys)

    # Index back into the ORIGINAL (non-standardized) 'new' to preserve all columns
    result = new.iloc[new_keys[mask].index].copy()

    return result



def post_process(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all post-processing transformations. """

    if df.empty:
        return df

    df = df.copy()

    print("  1. Converting types...")
    df = auto_convert_coolumns(df)

    print("  2. Renaming columns (French → English)...")
    df = rename_to_english(df)

    print("  3. Mapping categorical values...")
    df = apply_categorical_mappings(df)

    print("  4. Adding derived columns...")
    df = flood_alert(df)

    print("  5. Reordering columns...")
    df = order_column(df)

    print("  6. Sorting and resetting index...")
    df = df.sort_values(["record_date", "station_code"]).reset_index(drop=True)


    return df

