from typing import Iterator

import clickhouse_connect
from clickhouse_connect.driver import Client

from src.core.logger import LoggerService


def clickhouse_client_resource(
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
) -> Iterator[Client]:
    
    client = None
    try:
        logger.info(f"Creating ClickHouse client for {host}:{port}/{database}")
        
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
            logger.info("ClickHouse client connected successfully")
            logger.info(f"result: {result.result_rows}")
        except Exception as e:
            logger.warning(f"Failed to verify connection to ClickHouse: {e}")
        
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
