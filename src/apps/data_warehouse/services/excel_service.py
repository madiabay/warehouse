import io
import pandas as pd
from fastapi import UploadFile
from pydantic import ValidationError

from src.apps.data_warehouse.exceptions import (
    ExcelFileParsingError,
    InvalidExcelFormatError,
    DataValidationError,
)
from src.apps.data_warehouse.infrastructure.api.schemas.requests.employee_schemas import (
    CreateEmployeeSchema,
    CreateEmployeeHealthMetricSchema,
)


class ExcelService:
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
                employee_aliases = CreateEmployeeSchema.get_all_aliases()
                employee_data = CreateEmployeeSchema(
                    iin=row_dict[employee_aliases['iin']],
                    full_name=row_dict[employee_aliases['full_name']],
                    birth_date=row_dict[employee_aliases['birth_date']],
                    employee_number=row_dict[employee_aliases['employee_number']],
                    job_title=row_dict[employee_aliases['job_title']],
                    department_name=row_dict[employee_aliases['department_name']],
                    branch_name=row_dict[employee_aliases['branch_name']],
                    enterprise_name=row_dict[employee_aliases['enterprise_name']],
                )
                
                employees_valid_rows.append(employee_data.model_dump())
                employee_health_aliases = CreateEmployeeHealthMetricSchema.get_all_aliases()
                employee_health_data = CreateEmployeeHealthMetricSchema(
                    iin=row_dict[employee_health_aliases['iin']],
                    body_temperature=row_dict[employee_health_aliases['body_temperature']],
                    alcohol_level=row_dict[employee_health_aliases['alcohol_level']],
                    blood_pressure_upper=row_dict[employee_health_aliases['blood_pressure_upper']],
                    blood_pressure_lower=row_dict[employee_health_aliases['blood_pressure_lower']],
                    spo2=row_dict[employee_health_aliases['spo2']],
                    exam_date=row_dict[employee_health_aliases['exam_date']],
                    exam_status=row_dict[employee_health_aliases['exam_status']],
                    rejection_reason=row_dict[employee_health_aliases['rejection_reason']],
                )
                employee_health_metrics_valid_rows.append(employee_health_data.model_dump())
                
            except KeyError as e:
                missing_column = e.args[0]
                error_message = (
                    f"Required column is missing in the Excel file: {missing_column}. "
                    f"Please ensure all required columns are present in the file."
                )
                raise DataValidationError(
                    status_code=400,
                    detail=error_message
                )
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
