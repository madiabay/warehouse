import asyncio

import pandas as pd
from clickhouse_connect.driver import Client

from src.apps.data_warehouse.exceptions import (
    ClickHouseInsertError,
)
from src.apps.data_warehouse.interfaces.repository_interfaces import (
    ClickHouseRepositoryInterface,
)
from src.core.logger import LoggerService


class ClickHouseRepositoryImpl(ClickHouseRepositoryInterface):

    def __init__(
        self,
        clickhouse_client: Client,
        logger: LoggerService,
    ):
        self._client = clickhouse_client
        self._logger = logger

    async def insert_dataframes(
        self,
        data: pd.DataFrame,
        table_name: str,
        batch_size: int = 1000
    ) -> None:
        if data.empty:
            return

        try:
            total_rows = len(data)
            
            if total_rows <= batch_size:
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    self._client.insert_df,
                    table_name,
                    data
                )
            else:
                for i in range(0, total_rows, batch_size):
                    batch_df = data.iloc[i:i + batch_size]
                    
                    await asyncio.get_event_loop().run_in_executor(
                        None,
                        self._client.insert_df,
                        table_name,
                        batch_df
                    )
            self._logger.info(
                f"Successfully inserted {total_rows} records into table '{table_name}'"
            )

        except Exception as e:
            error_msg = f"Error inserting data into ClickHouse: {str(e)}"
            self._logger.error(error_msg)
            raise ClickHouseInsertError(
                status_code=500,
                detail=error_msg
            )

    async def check_connection(self) -> bool:
        try:
            await asyncio.get_event_loop().run_in_executor(
                None,
                self._client.command,
                "SELECT 1"
            )
            self._logger.info("Connection to ClickHouse successfully verified")
            return True
        except Exception as e:
            self._logger.error(f"Error connecting to ClickHouse: {str(e)}")
            return False
