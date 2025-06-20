import asyncio

import pandas as pd
from clickhouse_connect.driver import Client
from datetime import date

from src.apps.data_warehouse.exceptions import (
    ClickHouseInsertError,
)
from src.apps.data_warehouse.interfaces.repository_interfaces import (
    ClickHouseRepositoryInterface,
)
from src.core.logger import LoggerService
from src.core.settings import project_settings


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
            
            for start in range(0, total_rows, batch_size):
                batch_df = data.iloc[start : start + batch_size]
                await asyncio.get_running_loop().run_in_executor(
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
            await asyncio.get_running_loop().run_in_executor(
                None,
                self._client.command,
                "SELECT 1"
            )
            self._logger.info("Connection to ClickHouse successfully verified")
            return True
        except Exception as e:
            self._logger.error(f"Error connecting to ClickHouse: {str(e)}")
            return False
    
    async def get_prommed_exam_statistics(self, date_from: date, date_to: date):
        query = f"""
            SELECT
                date_of_check,
                count(*) AS total_exams,
                countIf(check_status = 'Недопуск') AS total_reject,
                round((total_reject / total_exams) * 100, 2) AS reject_percent,
                round(100 - reject_percent, 2) AS passed_percent,
                rejection_reason,
                countIf(rejection_reason IS NOT NULL) AS reason_count,
                if(total_reject = 0, 0, round((reason_count / total_reject) * 100, 2)) AS reason_percent
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.prommed
            WHERE date_of_check >= %(date_from)s AND date_of_check <= %(date_to)s
            GROUP BY
                date_of_check,
                rejection_reason
        """

        result = await asyncio.get_running_loop().run_in_executor(
            None,
            self._client.query,
            query,
            {
                'date_from': date_from, 
                'date_to': date_to
            }
        )
        columns = result.column_names
        rows = result.result_rows
        data = [dict(zip(columns, row)) for row in rows]

        return data
