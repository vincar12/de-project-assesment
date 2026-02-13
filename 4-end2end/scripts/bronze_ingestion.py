import boto3
import os
import logging
import sys
from botocore.client import Config

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 1. Connection settings (Matching your docker-compose)
MINIO_URL = "http://retail360-minio:9000"
ACCESS_KEY = "admin"
SECRET_KEY = "password"
BUCKET_NAME = "lake"

def ingest():
    try:
        logger.info("Starting Bronze Layer Ingestion")
        
        # Initialize the MinIO client
        logger.info(f"Connecting to MinIO at {MINIO_URL}")
        s3 = boto3.resource('s3',
                            endpoint_url=MINIO_URL,
                            aws_access_key_id=ACCESS_KEY,
                            aws_secret_access_key=SECRET_KEY,
                            config=Config(signature_version='s3v4', s3={'addressing_style': 'path'}),
                            region_name='us-east-1')
        logger.info("✅ Successfully connected to MinIO")
        
        # Create bucket if it doesn't exist
        logger.info(f"Checking if bucket '{BUCKET_NAME}' exists...")
        bucket = s3.Bucket(BUCKET_NAME)
        if bucket.creation_date is None:
            bucket.create()
            logger.info(f"✅ Created bucket: {BUCKET_NAME}")
        else:
            logger.info(f"✅ Bucket '{BUCKET_NAME}' already exists")

        # Upload files to the "bronze" folder
        logger.info("Preparing files for upload...")
        script_dir = os.path.dirname(os.path.abspath(__file__))
        parent_dir = os.path.dirname(script_dir)
        data_dir = os.path.join(parent_dir, 'data')
        
        files_to_upload = {
            os.path.join(data_dir, 'mock_customers.csv'): 'bronze/customers/customers.csv',
            os.path.join(data_dir, 'mock_transactions.json'): 'bronze/transactions/transactions.json'
        }
        
        uploaded_count = 0
        failed_count = 0

        for local_file, s3_path in files_to_upload.items():
            try:
                if os.path.exists(local_file):
                    file_size = os.path.getsize(local_file)
                    logger.info(f"Uploading {os.path.basename(local_file)} ({file_size} bytes) to {s3_path}...")
                    s3.Bucket(BUCKET_NAME).upload_file(local_file, s3_path)
                    logger.info(f"✅ Successfully uploaded {os.path.basename(local_file)} to s3://{BUCKET_NAME}/{s3_path}")
                    uploaded_count += 1
                else:
                    logger.error(f"❌ File not found: {local_file}")
                    failed_count += 1
            except Exception as e:
                logger.error(f"❌ Failed to upload {os.path.basename(local_file)}: {str(e)}")
                failed_count += 1
        
        # Summary
        logger.info(f"\n{'='*60}")
        logger.info(f"Bronze Layer Ingestion Complete")
        logger.info(f"Files uploaded: {uploaded_count}/{len(files_to_upload)}")
        if failed_count > 0:
            logger.warning(f"Files failed: {failed_count}")
        logger.info(f"{'='*60}\n")
        
        if failed_count > 0:
            sys.exit(1)
        
    except Exception as e:
        logger.error(f"❌ Fatal error during Bronze ingestion: {str(e)}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    ingest()