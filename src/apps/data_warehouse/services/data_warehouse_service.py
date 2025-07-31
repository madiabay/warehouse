from datetime import date
from fastapi import UploadFile
from typing import Optional, List, Dict, Any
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
    ) -> str:
        try:
            df = await self._excel_service.parse_excel_file(file=file)

            prommed_valid_df = self._excel_service.validate_dataframe_rows(
                df=df
            )

            if not prommed_valid_df.empty:
                await self._clickhouse_repository.insert_dataframes(
                    data=prommed_valid_df,
                    table_name=f"{project_settings.clickhouse.CLICKHOUSE_DATABASE}.prommed",
                    batch_size=batch_size
                )

            return f"Inserted {len(prommed_valid_df)} prommed records."

        except Exception as e:
            error_msg = f"Unexpected error during import: {str(e)}"
            raise ClickHouseInsertError(
                status_code=500,
                detail=error_msg
            )

    async def get_all_departments(self) -> List[Dict[str, Any]]:
        return await self._clickhouse_repository.get_all_departments()

    async def get_general_statistics(
            self, date_from: date, date_to: date) -> Dict[str, Any]:
        return await self._clickhouse_repository.get_general_statistics(date_from=date_from, date_to=date_to)

    async def get_top_rejected_employees(self,
                                         date_from: date,
                                         date_to: date,
                                         department_name: Optional[str] = None,
                                         limit: int = 10) -> List[Dict[str,
                                                                       Any]]:
        return await self._clickhouse_repository.get_top_rejected_employees(
            date_from=date_from,
            date_to=date_to,
            department_name=department_name,
            limit=limit
        )

    async def get_list_rejected_employees(self,
                                          date_from: date,
                                          date_to: date,
                                          department_name: Optional[str] = None,
                                          limit: int = 10) -> List[Dict[str,
                                                                        Any]]:
        return await self._clickhouse_repository.get_list_rejected_employees(
            date_from=date_from,
            date_to=date_to,
            department_name=department_name,
            limit=limit
        )

    async def get_rejection_reasons_statistics(
            self, date_from: date, date_to: date, department_name: Optional[str] = None) -> Dict[str, Any]:
        return await self._clickhouse_repository.get_rejection_reasons_statistics(
            date_from=date_from,
            date_to=date_to,
            department_name=department_name
        )

    async def get_department_rejections_statistics(
            self, date_from: date, date_to: date, department_name: Optional[str] = None) -> List[Dict[str, Any]]:
        return await self._clickhouse_repository.get_department_rejections_statistics(
            date_from=date_from,
            date_to=date_to,
            department_name=department_name
        )

    async def get_daily_rejections_statistics(
            self, date_from: date, date_to: date, department_name: Optional[str] = None) -> List[Dict[str, Any]]:
        return await self._clickhouse_repository.get_daily_rejections_statistics(
            date_from=date_from,
            date_to=date_to,
            department_name=department_name
        )

    async def import_age_gender_distribution_excel(
        self,
        file: UploadFile,
        batch_size: int = 1000,
    ) -> str:
        try:
            df = await self._excel_service.parse_excel_file(file=file)

            age_gender_valid_df = self._excel_service.validate_age_gender_distribution_rows(
                df=df)

            if not age_gender_valid_df.empty:
                await self._clickhouse_repository.insert_dataframes(
                    data=age_gender_valid_df,
                    table_name=f"{project_settings.clickhouse.CLICKHOUSE_DATABASE}.age_gender_distribution",
                    batch_size=batch_size
                )

            return f"Inserted {len(age_gender_valid_df)} age_gender_distribution records."

        except Exception as e:
            error_msg = f"Unexpected error during import: {str(e)}"
            raise ClickHouseInsertError(
                status_code=500,
                detail=error_msg
            )

    async def import_patient_attachment_changes_excel(
        self,
        file: UploadFile,
        batch_size: int = 1000,
    ) -> str:
        try:
            df = await self._excel_service.parse_excel_file(file=file)

            patient_attachment_changes_valid_df = self._excel_service.validate_patient_attachment_changes_rows(
                df=df)

            if not patient_attachment_changes_valid_df.empty:
                await self._clickhouse_repository.insert_dataframes(
                    data=patient_attachment_changes_valid_df,
                    table_name=f"{project_settings.clickhouse.CLICKHOUSE_DATABASE}.patient_attachment_changes",
                    batch_size=batch_size
                )

            return f"Inserted {len(patient_attachment_changes_valid_df)} patient_attachment_changes records."

        except Exception as e:
            error_msg = f"Unexpected error during import2: {str(e)}"
            raise ClickHouseInsertError(
                status_code=500,
                detail=error_msg
            )

    async def import_medical_area_stats_excel(
        self,
        file: UploadFile,
        batch_size: int = 1000,
    ) -> str:
        try:
            df = await self._excel_service.parse_excel_file(file=file)

            medical_area_stats_valid_df = self._excel_service.validate_medical_area_stats_rows(
                df=df)

            if not medical_area_stats_valid_df.empty:
                await self._clickhouse_repository.insert_dataframes(
                    data=medical_area_stats_valid_df,
                    table_name=f"{project_settings.clickhouse.CLICKHOUSE_DATABASE}.medical_area_stats",
                    batch_size=batch_size
                )

            return f"Inserted {len(medical_area_stats_valid_df)} medical_area_stats records."

        except Exception as e:
            error_msg = f"Unexpected error during import: {str(e)}"
            raise ClickHouseInsertError(
                status_code=500,
                detail=error_msg
            )

    async def get_medical_area_statistics(
            self, date_from: date, date_to: date) -> List[Dict[str, Any]]:
        return await self._clickhouse_repository.get_medical_area_statistics(
            date_from=date_from,
            date_to=date_to
        )

    async def get_patient_attachment_changes_statistics(
            self, date_from: date, date_to: date) -> Dict[str, Any]:
        return await self._clickhouse_repository.get_patient_attachment_changes_statistics(
            date_from=date_from,
            date_to=date_to
        )

    async def get_patient_attachment_changes_list(
            self, date_from: date, date_to: date) -> List[Dict[str, Any]]:
        return await self._clickhouse_repository.get_patient_attachment_changes_list(
            date_from=date_from,
            date_to=date_to
        )

    async def get_gender_distribution_statistics(self) -> Dict[str, Any]:
        return await self._clickhouse_repository.get_gender_distribution_statistics()

    async def get_age_group_gender_distribution(self) -> List[Dict[str, Any]]:
        return await self._clickhouse_repository.get_age_group_gender_distribution()

    async def get_country_distribution_statistics(self) -> Dict[str, Any]:
        return await self._clickhouse_repository.get_country_distribution_statistics()
