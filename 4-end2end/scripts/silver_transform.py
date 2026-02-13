from pyspark.sql import SparkSession
from pyspark.sql.functions import col, current_timestamp, to_timestamp
import logging
import sys

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

spark = None

try:
    logger.info("Starting Silver Layer Transformation")
    
    # 1. Setup Spark to talk to MinIO
    logger.info("Initializing Spark Session with MinIO configuration")
    spark = SparkSession.builder \
        .appName("Retail360-Silver") \
        .config("spark.hadoop.fs.s3a.endpoint", "http://minio:9000") \
        .config("spark.hadoop.fs.s3a.access.key", "admin") \
        .config("spark.hadoop.fs.s3a.secret.key", "password") \
        .config("spark.hadoop.fs.s3a.path.style.access", "true") \
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem") \
        .config("spark.jars.packages", "org.apache.hadoop:hadoop-aws:3.3.4") \
        .config("spark.sql.legacy.timeParserPolicy", "LEGACY") \
        .getOrCreate()
    
    # SILENCE THE NOISE: Set Spark log level to WARN
    spark.sparkContext.setLogLevel("WARN")
    
    logger.info("Spark Session created successfully (Internal logs silenced)")
    logger.info("Spark Session created successfully")
    
    # 2. READ BRONZE DATA
    logger.info("Reading bronze data from MinIO...")
    df_trans = spark.read.option("multiLine", "true").json("s3a://lake/bronze/transactions/transactions.json")
    logger.info(f"Loaded {df_trans.count()} transaction records")
    
    df_cust = spark.read.csv("s3a://lake/bronze/customers/customers.csv", header=True)
    logger.info(f"Loaded {df_cust.count()} customer records")

    # 3. CLEANING
    logger.info("Applying data quality filters...")

    # Ensure user_id is Integer in both dataframes
    df_trans = df_trans.withColumn("user_id", col("user_id").cast("int"))
    df_cust = df_cust.withColumn("user_id", col("user_id").cast("int"))

    # Use .cast("timestamp") instead of to_timestamp with a fixed pattern
    clean_trans = df_trans.withColumn(
        "timestamp", col("timestamp").cast("timestamp")
    ).filter(
        (col("amount") > 0) & 
        (col("user_id").isNotNull()) & 
        (col("timestamp").isNotNull()) & # Ensure parsing succeeded
        (col("timestamp") <= current_timestamp())
    )
    
    clean_count = clean_trans.count()
    dirty_count = df_trans.count() - clean_count
    logger.info(f"Cleaned data: {clean_count} records retained, {dirty_count} dirty records removed")
    
    # 4. THE JOIN (Enrichment)
    logger.info("Enriching transactions with customer data...")
    silver_df = clean_trans.join(df_cust, on="user_id", how="inner")
    logger.info(f"Enriched dataset: {silver_df.count()} records after join")
    
    # 5. WRITE TO SILVER (Parquet Format)
    logger.info("Writing Silver layer data to MinIO...")
    silver_df.write.mode("overwrite").parquet("s3a://lake/silver/transactions_enriched/")
    logger.info("✅ Silver Layer Created: Dirty records removed and data enriched!")
    
except Exception as e:
    logger.error(f"❌ Error during Silver transformation: {str(e)}", exc_info=True)
    sys.exit(1)
    
finally:
    if spark:
        spark.stop()
        logger.info("Spark Session closed")