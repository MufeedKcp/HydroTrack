from pathlib import Path
import pandas as pd
from typing import Dict
from extract.main import loading_config, LoadConfig

def create_output_dir(use_mock: bool = False) -> None:
    """Create output directory (and parents) if it does not already exist. """
    output_dir = loading_config.mock_output_dir if use_mock else loading_config.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)


def create_metadata(df: pd.DataFrames, config: LoadConfig) -> Dict:
    """Generate metadata from DataFrame and config"""
    if df.empty or "record_date" not in df.columns:
        first_date = "unknown"
        last_date = "unknown"

    else:
        first_date = df["record_date"].min().strftime("%Y-%m-%d")
        last_date = df["record_date"].max().strftime("%Y-%m-%d")

    return {
        "title": config.title,
        "id": config.dataset_slug,
        "licenses": [{"name": config.license_name}],
        "keywords": config.keywords,
        "temporalCoverage": {"startDate": first_date, "endDate": last_date},
        "geospatialCoverage": config.geospatial_coverage,
        "updateFrequency": config.update_frequency,
    }



def save_to_folder(df: pd.DataFrame) -> None:
    """Save the API dataset into a local folder as a CSV file."""

    output_dir = Path(LoadConfig.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = pd.Timestamp.now().strftime("%Y%m%d_%H%M%S")
    file_path = output_dir / f"api_dataset_{timestamp}.csv"

    print("Saving API dataset...")
    print(f"Destination: {file_path}")

    try:
        df.to_csv(file_path, index=False)
        print(f"Successfully saved dataset to: {file_path}")

    except OSError as e:
        print(f"Error saving dataset: {e}")
        raise
