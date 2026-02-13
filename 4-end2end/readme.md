I managed to finish the Optional task to the point of airflow DAG scheduling. The structure of the project is: Mock data generation -> bronze ingestion -> silver transformation -> gold aggregation

When the Airflow DAG is triggered it will run the end to end process starting with ingesting data from the data subfolder to the Minio data lake using the `bronze_ingestion.py` script.

Once data is ingested and detected by the airflow sensors, it is then transformed and cleaned using the `silver_transform.py` script to join the 2 different data source into 1 parquet.

After data is in parquet format, the `gold_aggregate` takes the data from the silver bucket, aggregates and calculates, then write to postgres for analysis.

After using airflow i noticed that there is a big slowdown due to the need to download everytime the flow is triggered. This leads e to believe that the next step could be optimizing speed with custom docker images.