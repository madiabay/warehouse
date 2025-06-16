from datetime import date
from fastapi import UploadFile
from src.apps.data_warehouse.interfaces.repository_interfaces import (
    ClickHouseRepositoryInterface,
)
from src.apps.data_warehouse.services.excel_service import ExcelService
from src.apps.data_warehouse.exceptions import ClickHouseInsertError
from src.core.settings import project_settings


class DataWarehouseService:
    def __init__(
        self,
        excel_service: ExcelService,
        clickhouse_repository: ClickHouseRepositoryInterface,
    ):
        self._excel_service = excel_service
        self._clickhouse_repository = clickhouse_repository

    async def import_excel_data(
        self,
        file: UploadFile,
        batch_size: int = 1000,
    ):
        try:
            df = await self._excel_service.parse_excel_file(file=file)
            
            employees_valid_df, employee_health_metrics_valid_df = self._excel_service.validate_dataframe_rows(
                df=df
            )
            
            if not employees_valid_df.empty:
                await self._clickhouse_repository.insert_dataframes(
                    data=employees_valid_df,
                    table_name=f"{project_settings.clickhouse.CLICKHOUSE_DATABASE}.employees",
                    batch_size=batch_size
                )
            
            if not employee_health_metrics_valid_df.empty:
                await self._clickhouse_repository.insert_dataframes(
                    data=employee_health_metrics_valid_df,
                    table_name=f"{project_settings.clickhouse.CLICKHOUSE_DATABASE}.employee_health_metrics",
                    batch_size=batch_size
                )
            
            return f"Inserted {len(employees_valid_df)} employee records and {len(employee_health_metrics_valid_df)} health metric records."
        
        except Exception as e:
            error_msg = f"Unexpected error during import: {str(e)}"
            raise ClickHouseInsertError(
                status_code=500,
                detail=error_msg
            )
    
    async def get_prommed_exam_statistics(self, date_from: date, date_to: date):
        return await self._clickhouse_repository.get_prommed_exam_statistics(date_from=date_from, date_to=date_to)
