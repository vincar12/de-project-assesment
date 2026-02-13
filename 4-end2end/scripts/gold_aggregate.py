from pyspark.sql import SparkSession
from pyspark.sql.functions import col, hour, sum, count, desc
import logging
import sys

# 1. Setup Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

spark = None

try:
    logger.info("Starting Gold Layer Transformation Job")

    # 2. Initialize Spark
    spark = SparkSession.builder \
        .appName("Retail360-Gold") \
        .config("spark.hadoop.fs.s3a.endpoint", "http://minio:9000") \
        .config("spark.hadoop.fs.s3a.access.key", "admin") \
        .config("spark.hadoop.fs.s3a.secret.key", "password") \
        .config("spark.hadoop.fs.s3a.path.style.access", "true") \
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem") \
        .getOrCreate()

    # Mute Spark internal noise
    spark.sparkContext.setLogLevel("WARN")
    logger.info("Spark Session established")

    # 3. Database Connection Config
    db_url = "jdbc:postgresql://retail360_postgres:5432/retail_gold"
    db_properties = {
        "user": "de_user",
        "password": "de_password",
        "driver": "org.postgresql.Driver"
    }

    # 4. Read Silver Data
    logger.info("Reading Silver data from MinIO...")
    df_silver = spark.read.parquet("s3a://lake/silver/transactions_enriched/")
    silver_count = df_silver.count()
    logger.info(f"Successfully loaded {silver_count} records from Silver layer")

    # --- AGGREGATIONS ---

    # A. Total Sales per City
    logger.info("Calculating Total Sales per City...")
    city_sales = df_silver.groupBy("city") \
        .agg(sum("amount").alias("total_sales")) \
        .orderBy(desc("total_sales"))

    # B. Top 5 Spenders
    logger.info("Calculating Top 5 Spenders...")
    top_spenders = df_silver.groupBy("user_id", "name") \
        .agg(sum("amount").alias("total_spent")) \
        .orderBy(desc("total_spent")).limit(5)

    # C. Sales Trends by Hour
    logger.info("Calculating Sales Trends by Hour...")
    hourly_trends = df_silver.withColumn("hour", hour("timestamp")) \
        .groupBy("hour") \
        .agg(sum("amount").alias("hourly_revenue"), 
             count("transaction_id").alias("transaction_count")) \
        .orderBy("hour")

    # --- LOADING TO POSTGRES (DATA MART) ---

    logger.info("Pushing aggregated tables to PostgreSQL (Data Mart)...")
    
    city_sales.write.jdbc(db_url, "city_sales", mode="overwrite", properties=db_properties)
    logger.info("✅ Table 'city_sales' written successfully")

    top_spenders.write.jdbc(db_url, "top_spenders", mode="overwrite", properties=db_properties)
    logger.info("✅ Table 'top_spenders' written successfully")

    hourly_trends.write.jdbc(db_url, "hourly_trends", mode="overwrite", properties=db_properties)
    logger.info("✅ Table 'hourly_trends' written successfully")

    logger.info("🚀 Gold Layer Transformation Complete!")

except Exception as e:
    logger.error(f"❌ Critical Error in Gold Layer: {str(e)}", exc_info=True)
    sys.exit(1)

finally:
    if spark:
        spark.stop()
        logger.info("Spark Session closed")