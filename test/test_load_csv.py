from extract.main import load_csv

df_missing = load_csv("/tmp/does_not_exist.csv")
print(df_missing.empty) 
