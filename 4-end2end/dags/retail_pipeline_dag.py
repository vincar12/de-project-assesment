from airflow import DAG
from airflow.providers.amazon.aws.sensors.s3 import S3KeySensor
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta

default_args = {
    'owner': 'airflow',
    'depends_on_past': False,
    'start_date': datetime(2026, 2, 13),
    'retries': 1,
    'retry_delay': timedelta(minutes=2),
}

with DAG(
    'retail360_e2e_automation',
    default_args=default_args,
    schedule_interval='@daily',
    catchup=False
) as dag:

    # 1. INGEST DATA TO BRONZE
    run_bronze = BashOperator(
        task_id='ingest_to_bronze',
        bash_command='docker exec retail360_spark python3 /opt/spark/work-dir/bronze_ingestion.py'
    )

    # 2. VERIFY BRONZE DATA ARRIVED
    verify_bronze = S3KeySensor(
        task_id='verify_bronze_data',
        bucket_name='lake',
        bucket_key='bronze/transactions/transactions.json',
        aws_conn_id='minio_conn',
        poke_interval=15,
        timeout=300
    )

    # 3. RUN SILVER TRANSFORMATION
    run_silver = BashOperator(
        task_id='run_silver_layer',
        bash_command='docker exec -u 0 retail360_spark /opt/spark/bin/spark-submit \
            --conf "spark.jars.ivy.timeout=600" \
            --master "local[*]" \
            --packages org.apache.hadoop:hadoop-aws:3.3.4 \
            /opt/spark/work-dir/silver_transform.py'
            )

    # 4. RUN GOLD AGGREGATION
    run_gold = BashOperator(
        task_id='run_gold_layer',
        bash_command='docker exec retail360_spark /opt/spark/bin/spark-submit '
                     '--master "local[*]" '
                     '--conf "spark.driver.extraJavaOptions=-Divy.cache.dir=/tmp -Divy.home=/tmp" '
                     '--packages org.apache.hadoop:hadoop-aws:3.3.4,org.postgresql:postgresql:42.5.0 '
                     '/opt/spark/work-dir/gold_aggregate.py'
    )

    # NEW TASK: INSTALL PYTHON DEPENDENCIES IN SPARK CONTAINER
    install_deps = BashOperator(
    task_id='install_spark_python_deps',
    bash_command='docker exec -u 0 retail360_spark pip install boto3 requests "urllib3<1.27"'
    )

    # New Lineage:
    install_deps >> run_bronze >> verify_bronze >> run_silver >> run_gold
