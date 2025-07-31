import clickhouse_connect
from clickhouse_connect.driver import Client

from src.core.logger import LoggerService
from src.core.settings import project_settings


def _create_tables(client: Client, logger: LoggerService) -> None:
    tables = [
        {
            "name": "prommed",
            "query": f"""
            CREATE TABLE IF NOT EXISTS {project_settings.clickhouse.CLICKHOUSE_DATABASE}.prommed (
                iin FixedString(12),
                full_name String,
                birth_date Date32,
                employee_number String,
                job_title String,
                department_name String,
                branch_name String,
                enterprise_name String,
                body_temperature Float32,
                alcohol_level Float32,
                blood_pressure_upper UInt16,
                blood_pressure_lower UInt16,
                spo2 UInt8,
                date_of_check Date,
                check_status Enum8('Допуск' = 1, 'Недопуск' = 2),
                rejection_reason Nullable(Enum8(
                    'Температура' = 1,
                    'Алкоголь' = 2,
                    'АД' = 3,
                    'SpO2' = 4
                ))
            ) ENGINE = MergeTree()
            ORDER BY (iin, date_of_check);
            """
        },
        {
            "name": "age_gender_distribution",
            "query": f"""
            CREATE TABLE IF NOT EXISTS {project_settings.clickhouse.CLICKHOUSE_DATABASE}.age_gender_distribution (
                age UInt8,
                total_all UInt32,
                total_men UInt32,
                total_women UInt32,
                city_total UInt32,
                city_men UInt32,
                city_women UInt32,
                village_total UInt32,
                village_men UInt32,
                village_women UInt32
            ) ENGINE = MergeTree()
            ORDER BY (age);
            """
        },
        {
            "name": "patient_attachment_changes",
            "query": f"""
            CREATE TABLE IF NOT EXISTS {project_settings.clickhouse.CLICKHOUSE_DATABASE}.patient_attachment_changes (
                medical_area_name String,
                full_name String,
                iin FixedString(12),
                date_of_birth Date32,
                gender Enum8('Мужской' = 1, 'Женский' = 2),
                detachment_date Date,
                address String,
                medical_organization_name Nullable(String)
            ) ENGINE = MergeTree()
            ORDER BY (iin, detachment_date);
            """
        },
        {
            "name": "medical_area_stats",
            "query": f"""
            CREATE TABLE IF NOT EXISTS {project_settings.clickhouse.CLICKHOUSE_DATABASE}.medical_area_stats (
                medical_area_name String,
                age UInt8,
                total UInt32,
                rural_population_total UInt32,
                men_total UInt32,
                rural_population_men UInt32,
                women_total UInt32,
                rural_population_women UInt32,
                other_unknown UInt32,
                kazakhstan_count UInt32,
                russia_count UInt32,
                belarus_count UInt32,
                kyrgyzstan_count UInt32,
                armenia_count UInt32,
                other_countries_count UInt32
            ) ENGINE = MergeTree()
            ORDER BY (medical_area_name, age);
            """
        },
    ]

    for table in tables:
        try:
            client.command(table["query"])
            logger.info(f"Table '{table['name']}' has been created or already exists")
        except Exception as e:
            logger.error(f"Error creating table '{table['name']}': {e}")
            raise


def clickhouse_client_factory(
    host: str,
    port: int,
    database: str,
    user: str,
    password: str,
    logger: LoggerService,
    secure: bool = False,
    compress: bool = True,
    connect_timeout: int = 10,
    send_receive_timeout: int = 300,
) -> Client:
    
    client = None
    try:
        client = clickhouse_connect.get_client(
            host=host,
            port=port,
            database=database,
            username=user,
            password=password,
            secure=secure,
            compress=compress,
            connect_timeout=connect_timeout,
            send_receive_timeout=send_receive_timeout,
        )
        
        # Check connection
        result = client.query("SELECT 1")
        logger.info(f"ClickHouse client connected successfully. Result: {result.result_rows}")
        
        # Create tables if they don't exist
        _create_tables(client, logger)
        
        return client
        
    except Exception as e:
        logger.error(f"ClickHouse connection or initialization error: {e}")
        if client:
            client.close()
        raise
