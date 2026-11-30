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
    "publish_url": "",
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


api_config = APIConfig()
station_config = StationConfig()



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