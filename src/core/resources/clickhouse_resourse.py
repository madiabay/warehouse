import asyncio
import clickhouse_connect
from clickhouse_connect.driver import Client
from typing import AsyncIterator

from src.core.logger import LoggerService
from src.core.settings import project_settings


async def _create_tables(client: Client, logger: LoggerService) -> None:
    tables = [
        {
            "name": "employees",
            "query": f"""
            CREATE TABLE IF NOT EXISTS {project_settings.clickhouse.CLICKHOUSE_DATABASE}.employees (
                iin FixedString(12),
                full_name String,
                birth_date Date32,
                employee_number String,
                job_title String,
                department_name String,
                branch_name String,
                enterprise_name String,
                updated_at DateTime DEFAULT now()
            ) ENGINE = ReplacingMergeTree(updated_at)
            ORDER BY iin;
            """
        },
        {
            "name": "employee_health_metrics",
            "query": f"""
            CREATE TABLE IF NOT EXISTS {project_settings.clickhouse.CLICKHOUSE_DATABASE}.employee_health_metrics (
                iin FixedString(12),
                body_temperature Float32,
                alcohol_level Float32,
                blood_pressure_upper UInt16,
                blood_pressure_lower UInt16,
                spo2 UInt8,
                exam_date Date,
                exam_status Enum8('Допуск' = 1, 'Недопуск' = 2),
                rejection_reason Nullable(Enum8(
                    'Температура' = 1,
                    'Алкоголь' = 2,
                    'АД' = 3,
                    'SpO2' = 4
                ))
            ) ENGINE = MergeTree()
            ORDER BY (iin, exam_date);
            """
        }
    ]

    for table in tables:
        try:
            await asyncio.get_event_loop().run_in_executor(
                None,
                client.command,
                table["query"]
            )
            logger.info(f"Table '{table['name']}' has been created or already exists")
        except Exception as e:
            logger.error(f"Error creating table '{table['name']}': {e}")
            raise


async def clickhouse_client_resource(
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
) -> AsyncIterator[Client]:
    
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
        try:
            result = client.query("SELECT 1")
            logger.info(f"ClickHouse client connected successfully. Result: {result.result_rows}")
            await _create_tables(client, logger)
        except Exception as e:
            logger.error(f"ClickHouse initialization error: {e}")
            raise
        
        yield client
        
    except Exception as e:
        logger.error(f"Error creating ClickHouse client: {e}")
        raise
    finally:
        if client:
            try:
                client.close()
                logger.info("ClickHouse client closed")
            except Exception as e:
                logger.error(f"Error closing ClickHouse client: {e}")
