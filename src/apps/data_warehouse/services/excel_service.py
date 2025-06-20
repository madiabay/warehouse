import io
import pandas as pd
from fastapi import UploadFile
from pydantic import ValidationError

from src.apps.data_warehouse.exceptions import (
    ExcelFileParsingError,
    InvalidExcelFormatError,
    DataValidationError,
)
from src.apps.data_warehouse.infrastructure.api.schemas.requests.prommed_requests import (
    CreatePrommedSchema,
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

            df_clean = df.dropna(how='all')
            if df_clean.empty:
                raise InvalidExcelFormatError(
                    status_code=400,
                    detail="Excel file is empty or has no data."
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
        prommed_schema_aliases = CreatePrommedSchema.get_all_aliases()
        df_clean = df.where(pd.notnull(df), None)
        column_mapping = {alias: field_name for field_name, alias in prommed_schema_aliases.items()}
        df_clean = df_clean.rename(columns=column_mapping)

        fields_to_update = ['iin', 'birth_date', 'date_of_check', 'employee_number']

        for index, row_data in df_clean.iterrows():
            try:
                validated_schema = CreatePrommedSchema(
                    iin=row_data['iin'],
                    full_name=row_data['full_name'],
                    birth_date=row_data['birth_date'],
                    employee_number=row_data['employee_number'],
                    job_title=row_data['job_title'],
                    department_name=row_data['department_name'],
                    branch_name=row_data['branch_name'],
                    enterprise_name=row_data['enterprise_name'],
                    body_temperature=row_data['body_temperature'],
                    alcohol_level=row_data['alcohol_level'],
                    blood_pressure_upper=row_data['blood_pressure_upper'],
                    blood_pressure_lower=row_data['blood_pressure_lower'],
                    spo2=row_data['spo2'],
                    date_of_check=row_data['date_of_check'],
                    check_status=row_data['check_status'],
                    rejection_reason=row_data['rejection_reason'],
                )

                for field in fields_to_update:
                    df_clean.loc[index, field] = getattr(validated_schema, field)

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
            
        return df_clean
