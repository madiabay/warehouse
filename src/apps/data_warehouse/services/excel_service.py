import io
import pandas as pd
from typing import List, Optional
from fastapi import UploadFile
from pydantic import ValidationError

from src.apps.data_warehouse.exceptions import (
    ExcelFileParsingError,
    InvalidExcelFormatError,
    DataValidationError,
)
from src.core.logger import LoggerService
from src.apps.data_warehouse.infrastructure.api.schemas.requests.employee_schemas import (
    CreateEmployeeSchema,
    CreateEmployeeHealthMetricSchema,
)


class ExcelService:
    def __init__(self, logger: LoggerService):
        self._logger = logger

    async def parse_excel_file(
        self, 
        file: UploadFile,
        sheet_name: int | str = 0
    ) -> pd.DataFrame:
        try:
            content = await file.read()
            
            df = pd.read_excel(
                io.BytesIO(content),
                sheet_name=sheet_name,
                engine='openpyxl',
                dtype={
                    'ИИН': str,
                    'Табельный номер': str
                }
            )

            if df.empty:
                raise InvalidExcelFormatError(
                    status_code=400,
                    detail="Excel file is empty or has no data."
                )
            
            # Remove empty rows
            df_clean = df.dropna(how='all')
            
            self._logger.info(
                f"Excel file '{file.filename}' parsed successfully. "
                f"Rows: {len(df_clean)}, Columns: {len(df_clean.columns)}"
            )

            return df_clean
        
        except Exception as e:
            raise ExcelFileParsingError(
                status_code=400,
                detail=f"Failed to read the Excel file: {str(e)}"
            )

    def validate_dataframe_rows(
        self, 
        df: pd.DataFrame,
    ):
        employees_valid_rows = []
        employee_health_metrics_valid_rows = []
        
        for index, row in df.iterrows():
            try:
                # Конвертируем строку в словарь, заменяя NaN на None
                row_dict = row.to_dict()
                row_dict = {k: (None if pd.isna(v) else v) for k, v in row_dict.items()}
                
                # Валидируем через Pydantic схему
                employee_data = CreateEmployeeSchema(**row_dict)
                employees_valid_rows.append(employee_data.model_dump())
                employee_health_data = CreateEmployeeHealthMetricSchema(**row_dict)
                employee_health_metrics_valid_rows.append(employee_health_data.model_dump())
                
            except ValidationError as e:
                error_message = (
                    f"Validation failed. An error was found in row {index + 2}. "
                    f"Error details: {e}"
                )
                raise DataValidationError(
                    status_code=400,
                    detail=error_message
                )
            except Exception as e:
                error_message = f"Unexpected validation error: {str(e)}"
                raise DataValidationError(
                    status_code=400,
                    detail=error_message
                )

        # Создаем DataFrame из валидных строк
        employees_valid_df = pd.DataFrame(employees_valid_rows) if employees_valid_rows else pd.DataFrame()
        employee_health_metrics_valid_df = pd.DataFrame(employee_health_metrics_valid_rows) if employee_health_metrics_valid_rows else pd.DataFrame()

        return employees_valid_df, employee_health_metrics_valid_df
