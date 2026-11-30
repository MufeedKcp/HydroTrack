from extract import main

df_missing = main.load_csv("/tmp/does_not_exist.csv")
print(df_missing.empty) 
