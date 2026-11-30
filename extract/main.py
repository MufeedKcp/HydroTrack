import os
import pandas as pd
import numpy as np
import requests
import subprocess
import random
from pathlib import Path
from dataclasses import dataclass, field
from datetime import time, timedelta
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



