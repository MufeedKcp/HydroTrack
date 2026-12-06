from tranform.schema import rename_to_english, rename_to_api_schema
import pandas as pd


sample_api_df = pd.DataFrame({"code_station": ["F700000109"]})
renamed_df = rename_to_english(sample_api_df)          # French → English
reversed_df = rename_to_api_schema(renamed_df)          # English → French

print(renamed_df)
print(reversed_df)