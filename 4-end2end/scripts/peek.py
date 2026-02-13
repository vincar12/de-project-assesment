import pandas as pd
import s3fs

# MinIO credentials
MINIO_URL = "http://localhost:9000"
ACCESS_KEY = "admin"  # or "minioadmin"
SECRET_KEY = "password" # or "minioadmin"

# Initialize s3fs
fs = s3fs.S3FileSystem(
    key=ACCESS_KEY,
    secret=SECRET_KEY,
    client_kwargs={'endpoint_url': MINIO_URL}
)

# Path to the specific parquet file in your silver bucket
# (Check MinIO UI to get the exact name of one of the part-xxxx.parquet files)
silver_bucket_path = "lake/silver/transactions_enriched/"

print("Listing files in Silver layer...")
files = [f for f in fs.ls(silver_bucket_path) if f.endswith('.parquet')]

if files:
    print(f"Reading: {files[0]}")
    # Read the first parquet file into a Pandas DataFrame
    with fs.open(files[0]) as f:
        df = pd.read_parquet(f)
    
    print("\n--- DATA PREVIEW ---")
    print(df.head(10))
    print("\n--- COLUMN TYPES ---")
    print(df.dtypes)
else:
    print("No parquet files found!")