import os
import pandas as pd
import numpy as np
import requests
import subprocess
import random
from pathlib import Path
from dataclasses import dataclass, field
from datetime import time, timedelta, date
from typing import Optional, Dict, List, Set, Tuple


pd.set_option("display.max_columns", None)
pd.set_option("display.max_colwidth", None)


config = {
    "stations": ["STN001", 'STN002'],
    "flood_threshold": 6000,
    "retry_count": 2,
    "timeout_seconds": 5
}


@dataclass
class APIConfig:
    """API configuration for HubEau data fetching.

    Think of this as the "address book" for the API.
    """
    use_mock: bool = True
    base_url: str = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab"
    metric: str = "HIXnJ" # Daily max water level (elaborated observations)
    
    # Pagination: fetch 20k records per request (API Limit)
    max_per_page: int = 20000
    timeout_seconds: int = 60


    def __post_init__(self):

        if self.max_per_page <= 0:
            raise ValueError("max_per_page must be positive")
        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")


@dataclass
class StationConfig:
    """Station monitoring configuration.

    The 'what' of data collection: which stations, what's a flood?
    """
    station_code: List[str] = field(default_factory=lambda: [
        "F700000109", "F700000110", "F700000111",
        "F700000102", "F700000103",
    ])
    flood_thresoshold_mm: int = 6000
    earilest_date: str = "1900-01-01"


@dataclass
class LoadConfig:
    """Loading dataset configuration"""
    dataset_slug: str = "grimespoint/paris-flood-dataset"
    input_csv: str = "cleaned/input/datasets/{slug}/paris_flood_dataset.csv"
    output_dir: Path = field(default_factory=lambda: Path("cleaned/working/cleaned_dataset"))
    mock_output_dir: Path = field(default_factory=lambda: Path("mock_output"))
    output_filename: str = "paris_flood_dataset.csv"
    mock_output_filename: str = "mock_flood_dataset.csv"
    metadata_filename: str = "dataset-metadata.json"

    # Metadata
    title: str = "Paris flood dataset"
    keywords: list = field(default_factory=lambda: [
        "tabular", "weather and climate", "environment", "europe", "time series analysis"
    ])
    geospatial_coverage: str = "Paris, France"
    update_frequency: str = "Weekly"
    license_name: str = "CC0-1.0"

    # Computed fields (set in __post_init__)
    output_csv_path: Path = field(init=False)
    metadata_path: Path = field(init=False)


    def __post__init__(self):
        """Compute derived paths after initialization"""
        self.input_csv = self.input_csv.format(slug=self.dataset_slug)
        self.output_csv_path = self.output_dir / self.output_filename
        self.metadata_path = self.output_dir / self.metadata_filename
        self.mock_output_filename = self.mock_output_dir / self.mock_output_filename




api_config = APIConfig()
station_config = StationConfig()
loading_config = LoadConfig()


def load_csv(path: str) -> pd.DataFrame:
    """Load CSV file or return empty DataFrame if file does not exist.

    Args:
        path (str): Full path to the CSV file.

    Returns:
        pd.DataFrame: Loaded data, or empty DataFrame if file not found.

    Raises:
        pd.errors.ParserError: If the CSV is malformed.
    """
    if os.path.exists(path):
        return pd.read_csv(path, low_memory=False, parse_dates=True, delimiter=",")
    return pd.DataFrame()


def determine_update_range(existing: pd.DataFrame) -> Tuple[bool, Optional[str]]:
    """determine wheather a update is needed from what date
    
    logic:
        -> checks if existing data contains yesterdays date
        -> if yes: No update is needed
        -> if No: start fetching from day after last data
        
    Returns:
        Tuple[should_update, start_date]
        
    """
    # Case 1: Nothing on disk
    if existing.empty:
        print("No existing data found. Will fetch all data from earliest date.")
        return True, station_config.earilest_date

    if "date_obs_elab" in existing.columns:
        record_colname = "date_obs_elab"
    elif "record_date" in existing.columns:
        record_colname = "record_date"
    else:
        raise KeyError("Missing date column: expected 'date_obs_elab' or 'record_date'")

    s = pd.to_datetime(existing[record_colname], errors="coerce")
    last_day = s.max().date()
    yesterday = date.today() - timedelta(days=1)



    # Case 2: already exist
    if last_day >= yesterday:
        print("\nDataset already covers yesterday or later. No update needed.")
        return False, None



    # Case 3: Fetch the gap
    next_day = (last_day + pd.Timedelta(days=1))
    print(f"\nWill retrieve data starting from: {next_day}")
    return True, next_day.isoformat()


requests.get("https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab",
             params={"code_entite": "F700000109", "size": 20000})


def generate_mock_api_data(station_code: str, start_date: str, num_days: int = 10) -> List[Dict]:
    """Generate realistic mock API data for demonstration.

    Simulates what HubEau API would return: list of observation dicts.
    """
    start = pd.to_datetime(start_date).date()
    records = []

    validation_statuses = ["Donnée validée", "Donnée brute", "Donnée pré-validée"]
    qualities = ["Bonne", "Non qualifiée", "Douteuse"]
    methods = ["Mesurée", "Calculée", "Expertisée"]

    for i in range(num_days):
        obs_date = start + timedelta(days=i)
        base_level = 5500 + int(station_code[-2:])
        noise = random.randint(-200, 200)
        water_level = base_level + noise

        record = {
            "code_site": "mock_" + station_code[1:],
            "code_station": "mock_" + station_code,
            "date_obs_elab": obs_date.isoformat(),
            "resultat_obs_elab": water_level,
            "date_prod": (obs_date + timedelta(days=1)).isoformat(),
            "code_statut": "1",
            "libelle_statut": random.choice(validation_statuses),
            "code_methode": "1",
            "libelle_methode": random.choice(methods),
            "code_qualification": "1",
            "libelle_qualification": random.choice(qualities),
            "longitude": 2.3522 + random.uniform(-0.01, 0.01),
            "latitude": 48.8566 + random.uniform(-0.01, 0.01),
            "grandeur_hydro_elab": "mock_HIXnJ",
        }

        records.append(record)

    return records



def fetch_single_station_data(station_code: str, start_date: str, use_mock: bool = True) -> pd.DataFrame:
    """Fetch all hydrometric data for a single station from mock API (default) or from the real endpoint.

    In production (cursor based pagination strategy):
    - Fetches max_per_page records per request
    - Continues until no new data or yesterday's date reached
    - Stop when: no data returned | last date >= yesterday | page was not full
    - Handles network errors gracefully
    """
    if use_mock:
        data = generate_mock_api_data(station_code, start_date, num_days=7)
        page_df = pd.DataFrame(data)
        page_df["date_obs_elabs"] = pd.to_datetime(page_df["date_obs_elabs"], errors="coerce").dt.normalize()
        return page_df


    else:
        session = requests.Session()
        frames = []
        cursor = start_date


        while True:
            params = {
                "code_entite": station_code,
                "grandeur_hydro_elab": api_config.metric, 
                "date_debut_obs_elab": cursor,
                "size": api_config.max_per_page
            }
            try:
                response = session.get(api_config.base_url, params=params, timeout=api_config.timeout_seconds)
                response.raise_for_status()

            except requests.RequestException as e:
                print(f"Error fetching data for station {station_code}: {e}")
                break

            data = response.json().get("data", [])
            if not data:
                break


            page_df = pd.DataFrame(data)
            page_df["date_obs_elabs"] = pd.to_datetime(page_df["date_obs_elabs"], errors="coerce").dt.normalize()
            frames.append(page_df)


            last_page_date = page_df["date_obs_elabs"].max()
            yesterday = date.today() - timedelta(days=1)

            if pd.isna(last_page_date) or last_page_date.date() >= yesterday:
                break

            cursor = (last_page_date + pd.Timedelta(days=1)).strftime("%Y-%m-%d")

            if len(data) < api_config.max_per_page:
                break

    if frames:
        return pd.concat(frames, ignore_index=True)
    return pd.DataFrame()


def fetch_all_data(start_date: str, use_mock: bool = True) -> pd.DataFrame:
    """Orchestrator: Fetch data for all configured stations. """
    frames = []

    for station_code in station_config.station_code:
        print(f"fetching data for station {station_code}")
        df_station = fetch_single_station_data(station_code, start_date, use_mock=use_mock)

        if not df_station.empty:
            print(f"Got {len(df_station)} records")
            frames.append(df_station)
        
        else:
            print("No data")

    if frames:
        return pd.concat(frames, ignore_index=True)
    return pd.DataFrame()

