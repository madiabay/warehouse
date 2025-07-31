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
    CreateAgeGenderDistributionSchema,
    CreatePatientAttachmentsSchema,
    CreateMedicalAreaStatsSchema,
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
        column_mapping = {
            alias: field_name for field_name,
            alias in prommed_schema_aliases.items()}
        df_clean = df_clean.rename(columns=column_mapping)

        fields_to_update = [
            'iin',
            'birth_date',
            'date_of_check',
            'employee_number']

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
                    df_clean.loc[index, field] = getattr(
                        validated_schema, field)

            except KeyError as e:
                missing_column = e.args[0]
                error_message = (
                    f"Required column is missing in the Excel file: {missing_column}. "
                    f"Please ensure all required columns are present in the file.")
                raise DataValidationError(
                    status_code=400,
                    detail=error_message
                )
            except ValidationError as e:
                error_message = (
                    f"Validation failed. An error was found in row {index + 2}. "
                    f"Error details: {e}")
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

    def validate_age_gender_distribution_rows(
        self,
        df: pd.DataFrame,
    ):
        age_gender_schema_aliases = CreateAgeGenderDistributionSchema.get_all_aliases()
        df_clean = df.where(pd.notnull(df), None)
        column_mapping = {
            alias: field_name for field_name,
            alias in age_gender_schema_aliases.items()}
        df_clean = df_clean.rename(columns=column_mapping)

        for index, row_data in df_clean.iterrows():
            try:
                validated_schema = CreateAgeGenderDistributionSchema(
                    age=row_data['age'],
                    total_all=row_data['total_all'],
                    total_men=row_data['total_men'],
                    total_women=row_data['total_women'],
                    city_total=row_data['city_total'],
                    city_men=row_data['city_men'],
                    city_women=row_data['city_women'],
                    village_total=row_data['village_total'],
                    village_men=row_data['village_men'],
                    village_women=row_data['village_women'],
                )

                for field_name in age_gender_schema_aliases.keys():
                    df_clean.loc[index, field_name] = getattr(
                        validated_schema, field_name)

            except KeyError as e:
                missing_column = e.args[0]
                error_message = (
                    f"Required column is missing in the Excel file: {missing_column}. "
                    f"Please ensure all required columns are present in the file.")
                raise DataValidationError(
                    status_code=400,
                    detail=error_message
                )
            except ValidationError as e:
                error_message = (
                    f"Validation failed. An error was found in row {index + 2}. "
                    f"Error details: {e}")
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

    def validate_patient_attachment_changes_rows(
        self,
        df: pd.DataFrame,
    ):
        patient_attachment_changes_schema_aliases = CreatePatientAttachmentsSchema.get_all_aliases()
        df_clean = df.where(pd.notnull(df), None)
        column_mapping = {
            alias: field_name for field_name,
            alias in patient_attachment_changes_schema_aliases.items()}
        df_clean = df_clean.rename(columns=column_mapping)

        for index, row_data in df_clean.iterrows():
            try:
                validated_schema = CreatePatientAttachmentsSchema(
                    medical_area_name=row_data['medical_area_name'],
                    full_name=row_data['full_name'],
                    iin=row_data['iin'],
                    date_of_birth=row_data['date_of_birth'],
                    gender=row_data['gender'],
                    detachment_date=row_data['detachment_date'],
                    address=row_data['address'],
                    medical_organization_name=row_data.get('medical_organization_name'),
                )

                for field_name in patient_attachment_changes_schema_aliases.keys():
                    validated_value = getattr(validated_schema, field_name)
                    df_clean.loc[index, field_name] = validated_value

            except KeyError as e:
                missing_column = e.args[0]
                error_message = (
                    f"Required column is missing in the Excel file: {missing_column}. "
                    f"Please ensure all required columns are present in the file.")
                raise DataValidationError(
                    status_code=400,
                    detail=error_message
                )
            except ValidationError as e:
                error_message = (
                    f"Validation failed. An error was found in row {index + 2}. "
                    f"Error details: {e}")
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

    def validate_medical_area_stats_rows(
        self,
        df: pd.DataFrame,
    ):
        medical_area_stats_schema_aliases = CreateMedicalAreaStatsSchema.get_all_aliases()
        df_clean = df.where(pd.notnull(df), None)
        column_mapping = {alias: field_name for field_name,
                          alias in medical_area_stats_schema_aliases.items()}
        df_clean = df_clean.rename(columns=column_mapping)

        for index, row_data in df_clean.iterrows():
            try:
                validated_schema = CreateMedicalAreaStatsSchema(
                    medical_area_name=row_data['medical_area_name'],
                    age=row_data['age'],
                    total=row_data['total'],
                    rural_population_total=row_data['rural_population_total'],
                    men_total=row_data['men_total'],
                    rural_population_men=row_data['rural_population_men'],
                    women_total=row_data['women_total'],
                    rural_population_women=row_data['rural_population_women'],
                    other_unknown=row_data['other_unknown'],
                    kazakhstan_count=row_data['kazakhstan_count'],
                    russia_count=row_data['russia_count'],
                    belarus_count=row_data['belarus_count'],
                    kyrgyzstan_count=row_data['kyrgyzstan_count'],
                    armenia_count=row_data['armenia_count'],
                    other_countries_count=row_data['other_countries_count'],
                )

                for field_name in medical_area_stats_schema_aliases.keys():
                    df_clean.loc[index, field_name] = getattr(
                        validated_schema, field_name)

            except KeyError as e:
                missing_column = e.args[0]
                error_message = (
                    f"Required column is missing in the Excel file: {missing_column}. "
                    f"Please ensure all required columns are present in the file.")
                raise DataValidationError(
                    status_code=400,
                    detail=error_message
                )
            except ValidationError as e:
                error_message = (
                    f"Validation failed. An error was found in row {index + 2}. "
                    f"Error details: {e}")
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
