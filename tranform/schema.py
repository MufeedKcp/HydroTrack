import pandas as pd

# Primary mapping: French API columns to English column names
api_to_en = {
    "code_site": "location_code",
    "code_station": "station_code",
    "date_obs_elab": "record_date",
    "resultat_obs_elab": "water_level_mm",
    "date_prod": "data_production_date",
    "code_statut": "validation_status_code",
    "libelle_statut": "validation_status",
    "code_methode": "production_method_code",
    "libelle_methode": "production_method",
    "code_qualification": "quality_code",
    "libelle_qualification": "quality_assessment",
    "longitude": "longitude",
    "latitude": "latitude",
    "grandeur_hydro_elab": "hubeau_elab_code",
}

en_to_api = {v: k for k, v in api_to_en.items()}


def rename_to_english(df: pd.DataFrame) -> pd.DataFrame:
    """Rename API column names to English schema names"""
    if df.empty:
        return df.copy()

    columns_to_rename = {}
    for src, dst in api_to_en.items():
        if src in df.columns and dst not in df.columns:
            columns_to_rename[src] = dst
    
    return df.rename(columns=columns_to_rename)


def rename_to_api_schema(df: pd.DataFrame) -> pd.DataFrame:
    """Rename English column names back to API schema names (defensive/reverse operation).
        Useful if you need to send data back in the APIs original format"""
    if df.empty:
        return df.copy()

    columns_to_rename = {k: v for k, v in en_to_api.items() if k in df.columns}
    return df.rename(columns=columns_to_rename)



CATEGORICAL_MAPPINGS = {
    "validation_status": {
        "Donnée validée": "validated",
        "Donnée brute": "raw",
        "Donnée pré-validée": "pre-validated",
    },
    "quality_assessment": {
        "Bonne": "good",
        "Non qualifiée": "unqualified",
        "Douteuse": "dubious",
    },
    "production_method": {
        "Calculée": "calculated",
        "Mesurée": "measured",
        "Expertisée": "expert-reviewed",
    },
}


def apply_categorical_mappings(df: pd.DataFrame) -> pd.DataFrame:
    """The function apply mappings, in order to standardize column names and category values"""
    df = df.copy()

    for column_name, mapping in CATEGORICAL_MAPPINGS.items():
        if column_name in df.items():
            df[column_name] = df[column_name].map(mapping).fillna(df[column_name])
    
    return df


COLUMN_ORDER = [
    # Primary identifiers & measurements
    "station_code", "record_date", "water_level_mm", "flood_alert",
    # Metadata about the observation
    "hubeau_elab_code", "data_production_date",
    "validation_status_code", "validation_status",
    "production_method_code", "production_method",
    "quality_code", "quality_assessment",
    # Geographic info (less important)
    "location_code", "longitude", "latitude",
]

def order_column(df: pd.DataFrame) -> pd.DataFrame:
    """Reorder columns to preferred order. """
    present_col = [c for c in COLUMN_ORDER if c in df.columns]
    other_col = [c for c in df.columns if c not in present_col]
    return df[present_col + other_col]
