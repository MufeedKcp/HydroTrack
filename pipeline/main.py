import pandas as pd
from extract.main import *
from tranform.main import *
from load.main import *

def run_etl_pipeline(use_mock: bool = True) -> pd.DataFrames:
    """Run the complete ETL pipeline: Extract → Transform → Load to CSV"""

    # STEP 1: LOAD EXISTING DATA
    if use_mock:
        loaded_df = pd.DataFrame(load_csv)
        loaded_df['date_obs_elab'] = pd.to_datetime(loaded_df['date_obs_elab'])
        loaded_df = rename_to_english(loaded_df)

    else:
        loaded_df = load_csv(LoadConfig.input_csv)

    # STEP 2: DETERMINE UPDATE RANGE
    should_update, start_date = determine_update_range(loaded_df)
    if not should_update:
        return loaded_df

    # STEP 3: EXTRACT (FETCH DATA)
    fetched_date = fetch_all_data(start_date=start_date, use_mock=use_mock)


    # STEP 4: TRANSFORM I - DEDUPLICATE
    dedupe_fetched_data = remove_duplicates(loaded_df, fetched_date)


    # STEP 5: TRANSFORM II - COMBINE (MERGE WITH EXISTING)
    new_df_english = rename_to_english(dedupe_fetched_data)
    merged_historical_and_new = pd.concat([loaded_df, new_df_english], ignore_index=True)


    # STEP 6: TRANSFORM III - POST-PROCESS
    processed_records = post_process(merged_historical_and_new)
    
    
    # STEP 7: EXPORT (LOAD TO CSV)
    create_output_dir(use_mock=use_mock)
    output_path  = LoadConfig.mock_output_filename if use_mock else LoadConfig.output_csv_path
    processed_records.to_csv(output_path, index=False, sep=",")


    return processed_records



def main() -> None:
    """Execute the full Paris Flood Monitoring ETL pipeline.

    EXTRACT
    1. Load the existing dataset from the Kaggle input mount
    2. Determine whether an update is needed (and from what date)
    3. Fetch new data from the Hub'Eau API

    TRANSFORM
    4. Deduplicate against the existing dataset
    5. Combine and post-process (type parsing, translation, derived cols...)

    LOAD
    6. Write the updated CSV and metadata file
    7. Publish the new dataset version to Kaggle

    Exits early if the dataset is already up to date.
    """

    final_dataset = run_etl_pipeline(use_mock=False)
    final_dataset.to_csv(LoadConfig.output_csv_path, index=False)
    create_metadata(final_dataset)


    print("\n[FINAL STEP] Loading into csv file ........")
    save_to_folder()




if __name__ == "__main__":
    main()


