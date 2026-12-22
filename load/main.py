from extract.main import *

def create_output_dir(use_mock: bool = False) -> None:
    """Create output directory (and parents) if it does not already exist. """
    output_dir = loading_config.mock_output_dir if use_mock else loading_config.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

