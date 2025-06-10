from fastapi import UploadFile
from src.apps.data_warehouse.interfaces.repository_interfaces import (
    ClickHouseRepositoryInterface,
)
from src.apps.data_warehouse.services.excel_service import ExcelService
from src.apps.data_warehouse.exceptions import ClickHouseInsertError
from src.core.logger import LoggerService


class DataWarehouseService:
    def __init__(
        self,
        excel_service: ExcelService,
        clickhouse_repository: ClickHouseRepositoryInterface,
        logger: LoggerService,
    ):
        self._excel_service = excel_service
        self._clickhouse_repository = clickhouse_repository
        self._logger = logger

    async def import_excel_data(
        self,
        file: UploadFile,
        batch_size: int = 1000,
    ):
        try:
            df = await self._excel_service.parse_excel_file(file=file)
            
            self._logger.info("Starting data validation")
            employees_valid_df, employee_health_metrics_valid_df = self._excel_service.validate_dataframe_rows(
                df=df
            )
            
            if not employees_valid_df.empty:
                await self._clickhouse_repository.insert_dataframes(
                    data=employees_valid_df,
                    table_name="default.employees",
                    batch_size=batch_size
                )
            
            if not employee_health_metrics_valid_df.empty:
                await self._clickhouse_repository.insert_dataframes(
                    data=employee_health_metrics_valid_df,
                    table_name="default.employee_health_metrics",
                    batch_size=batch_size
                )
            
            self._logger.info(f"File import '{file.filename}' completed successfully.")
            
            return f"Inserted {len(employees_valid_df)} employee records and {len(employee_health_metrics_valid_df)} health metric records."
        
        except Exception as e:
            error_msg = f"Unexpected error during import: {str(e)}"
            raise ClickHouseInsertError(
                status_code=500,
                detail=error_msg
            )
