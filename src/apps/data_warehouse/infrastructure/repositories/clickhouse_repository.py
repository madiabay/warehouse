import asyncio

import pandas as pd
from clickhouse_connect.driver import Client
from datetime import date
from typing import Optional, List, Dict, Any

from src.apps.data_warehouse.exceptions import (
    ClickHouseInsertError,
)
from src.apps.data_warehouse.interfaces.repository_interfaces import (
    ClickHouseRepositoryInterface,
)
from src.core.logger import LoggerService
from src.core.settings import project_settings
from src.apps.data_warehouse.domain.enums import ExamStatus, RejectionReason


class ClickHouseRepositoryImpl(ClickHouseRepositoryInterface):

    def __init__(
        self,
        clickhouse_client: Client,
        logger: LoggerService,
    ):
        self._client = clickhouse_client
        self._logger = logger

    def _build_filters(
        self,
        date_from: date,
        date_to: date,
        department_name: Optional[str] = None,
        limit: Optional[int] = None
    ) -> tuple[str, Dict[str, Any]]:

        params = {
            'check_status': ExamStatus.FAILED.value,
            'date_from': date_from,
            'date_to': date_to,
        }

        if limit is not None:
            params['limit'] = limit

        if department_name:
            return "AND department_name = %(department_name)s", {
                **params, 'department_name': department_name}
        return "", params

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
                batch_df = data.iloc[start: start + batch_size]
                await asyncio.to_thread(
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
            await asyncio.to_thread(
                self._client.command,
                "SELECT 1"
            )
            self._logger.info("Connection to ClickHouse successfully verified")
            return True
        except Exception as e:
            self._logger.error(f"Error connecting to ClickHouse: {str(e)}")
            return False

    async def get_all_departments(self) -> List[Dict[str, Any]]:
        query = f"""
            SELECT DISTINCT department_name
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.prommed
            ORDER BY department_name
        """

        result = await asyncio.to_thread(
            self._client.query,
            query
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            return [dict(zip(columns, row)) for row in rows]
        else:
            return []

    async def get_general_statistics(
            self, date_from: date, date_to: date) -> Dict[str, Any]:
        query = f"""
            WITH check_statistics AS (
                SELECT
                    count(*) as total_checks,
                    countIf(check_status = %(status_failed)s) as total_rejections,
                    countIf(rejection_reason = %(rejection_blood_pressure)s AND check_status = %(status_failed)s) as blood_pressure_rejections,
                    countIf(rejection_reason = %(rejection_temperature)s AND check_status = %(status_failed)s) as temperature_rejections,
                    countIf(rejection_reason = %(rejection_alcohol)s AND check_status = %(status_failed)s) as alcohol_rejections,
                    countIf(rejection_reason = %(rejection_spo2)s AND check_status = %(status_failed)s) as spo2_rejections
                FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.prommed
                WHERE date_of_check BETWEEN %(date_from)s AND %(date_to)s
            )
            SELECT
                total_checks,
                if(total_checks = 0, 0.0, round(total_rejections * 100.0 / total_checks, 2)) as rejection_percent,
                if(total_checks = 0, 0.0, round((total_checks - total_rejections) * 100.0 / total_checks, 2)) as approval_percent,
                if(total_checks = 0, 0.0, round(blood_pressure_rejections * 100.0 / total_checks, 2)) as arterial_pressure_rejection_percent,
                if(total_checks = 0, 0.0, round(temperature_rejections * 100.0 / total_checks, 2)) as temperature_rejection_percent,
                if(total_checks = 0, 0.0, round(alcohol_rejections * 100.0 / total_checks, 2)) as alcohol_rejection_percent,
                if(total_checks = 0, 0.0, round(spo2_rejections * 100.0 / total_checks, 2)) as spo2_rejection_percent
            FROM check_statistics
        """

        result = await asyncio.to_thread(
            self._client.query,
            query,
            {
                'status_failed': ExamStatus.FAILED.value,
                'rejection_blood_pressure': RejectionReason.BLOOD_PRESSURE.value,
                'rejection_temperature': RejectionReason.TEMPERATURE.value,
                'rejection_alcohol': RejectionReason.ALCOHOL.value,
                'rejection_spo2': RejectionReason.SPO2.value,
                'date_from': date_from,
                'date_to': date_to
            }
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            return dict(zip(columns, rows[0]))
        else:
            return {
                'total_checks': 0,
                'rejection_percent': 0.0,
                'approval_percent': 0.0,
                'arterial_pressure_rejection_percent': 0.0,
                'temperature_rejection_percent': 0.0,
                'alcohol_rejection_percent': 0.0,
                'spo2_rejection_percent': 0.0
            }

    async def get_top_rejected_employees(self,
                                         date_from: date,
                                         date_to: date,
                                         department_name: Optional[str] = None,
                                         limit: int = 10) -> List[Dict[str,
                                                                       Any]]:
        department_condition, query_params = self._build_filters(
            date_from, date_to, department_name, limit)

        query = f"""
            SELECT
                MAX(full_name) as full_name,
                COUNT(*) as total_rejections
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.prommed
            WHERE
                check_status = %(check_status)s AND
                date_of_check BETWEEN %(date_from)s AND %(date_to)s
                {department_condition}
            GROUP BY iin
            ORDER BY total_rejections DESC, full_name ASC
            LIMIT %(limit)s
        """

        result = await asyncio.to_thread(
            self._client.query,
            query,
            query_params
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            return [dict(zip(columns, row)) for row in rows]
        else:
            return []

    async def get_list_rejected_employees(self,
                                          date_from: date,
                                          date_to: date,
                                          department_name: Optional[str] = None,
                                          limit: int = 10) -> List[Dict[str,
                                                                        Any]]:
        department_condition, query_params = self._build_filters(
            date_from, date_to, department_name, limit)

        query = f"""
            SELECT
                full_name,
                job_title,
                department_name,
                date_of_check,
                rejection_reason
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.prommed
            WHERE
                check_status = %(check_status)s AND
                date_of_check BETWEEN %(date_from)s AND %(date_to)s
                {department_condition}
            ORDER BY full_name
            LIMIT %(limit)s
        """

        result = await asyncio.to_thread(
            self._client.query,
            query,
            query_params
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            return [dict(zip(columns, row)) for row in rows]
        else:
            return []

    async def get_rejection_reasons_statistics(
            self, date_from: date, date_to: date, department_name: Optional[str] = None) -> Dict[str, Any]:
        department_condition, query_params = self._build_filters(
            date_from, date_to, department_name)

        query = f"""
            SELECT
                rejection_reason,
                COUNT(*) as rejection_reason_count,
                ROUND(
                    (COUNT(*) * 100.0 / SUM(COUNT(*)) OVER()),
                    1
                ) as rejection_reason_percentage,
                SUM(COUNT(*)) OVER() as total_rejections
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.prommed
            WHERE
                check_status = %(check_status)s AND
                date_of_check BETWEEN %(date_from)s AND %(date_to)s
                {department_condition}
            GROUP BY rejection_reason
            ORDER BY rejection_reason_count DESC
        """

        result = await asyncio.to_thread(
            self._client.query,
            query,
            query_params
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            total_rejections = rows[0][columns.index('total_rejections')]

            rejection_reasons = []
            for row in rows:
                row_dict = dict(zip(columns, row))
                rejection_reasons.append({
                    'rejection_reason': row_dict['rejection_reason'],
                    'rejection_reason_count': row_dict['rejection_reason_count'],
                    'rejection_reason_percentage': row_dict['rejection_reason_percentage']
                })

            return {
                'total_rejections': total_rejections,
                'rejection_reasons': rejection_reasons
            }
        else:
            return {
                'total_rejections': 0,
                'rejection_reasons': []
            }

    async def get_department_rejections_statistics(
            self, date_from: date, date_to: date, department_name: Optional[str] = None) -> List[Dict[str, Any]]:
        department_condition, query_params = self._build_filters(
            date_from, date_to, department_name)

        query = f"""
            SELECT
                department_name,
                COUNT(*) as department_rejection_count,
                ROUND(
                    (COUNT(*) * 100.0 / SUM(COUNT(*)) OVER()),
                    1
                ) as department_rejection_percentage
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.prommed
            WHERE
                check_status = %(check_status)s AND
                date_of_check BETWEEN %(date_from)s AND %(date_to)s
                {department_condition}
            GROUP BY department_name
            ORDER BY department_rejection_count DESC
        """

        result = await asyncio.to_thread(
            self._client.query,
            query,
            query_params
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            return [dict(zip(columns, row)) for row in rows]
        else:
            return []

    async def get_daily_rejections_statistics(
            self, date_from: date, date_to: date, department_name: Optional[str] = None) -> List[Dict[str, Any]]:
        department_condition, query_params = self._build_filters(
            date_from, date_to, department_name)

        query = f"""
            SELECT
                date_of_check,
                COUNT(*) as date_of_check_count
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.prommed
            WHERE
                check_status = %(check_status)s AND
                date_of_check BETWEEN %(date_from)s AND %(date_to)s
                {department_condition}
            GROUP BY date_of_check
            ORDER BY date_of_check
        """

        result = await asyncio.to_thread(
            self._client.query,
            query,
            query_params
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            return [dict(zip(columns, row)) for row in rows]
        else:
            return []

    async def get_medical_area_statistics(
            self, date_from: date, date_to: date) -> List[Dict[str, Any]]:
        query = f"""
            SELECT
                medical_area_name,
                COUNT(*) as count_by_medical_area
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.patient_attachment_changes
            WHERE
                detachment_date BETWEEN %(date_from)s AND %(date_to)s
            GROUP BY medical_area_name
            ORDER BY count_by_medical_area DESC
        """

        result = await asyncio.to_thread(
            self._client.query,
            query,
            {
                'date_from': date_from,
                'date_to': date_to
            }
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            return [dict(zip(columns, row)) for row in rows]
        else:
            return []

    async def get_patient_attachment_changes_statistics(
            self, date_from: date, date_to: date) -> Dict[str, Any]:
        query = f"""
            SELECT
                COUNT(*) as total_patient_attachment_changes
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.patient_attachment_changes
            WHERE
                detachment_date BETWEEN %(date_from)s AND %(date_to)s
        """

        result = await asyncio.to_thread(
            self._client.query,
            query,
            {
                'date_from': date_from,
                'date_to': date_to
            }
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            return dict(zip(columns, rows[0]))
        else:
            return {'total_patient_attachment_changes': 0}

    async def get_patient_attachment_changes_list(
            self, date_from: date, date_to: date) -> List[Dict[str, Any]]:
        query = f"""
            SELECT
                iin,
                full_name,
                gender,
                detachment_date,
                medical_organization_name as medical_organization
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.patient_attachment_changes
            WHERE detachment_date BETWEEN %(date_from)s AND %(date_to)s
            ORDER BY detachment_date DESC, full_name ASC
        """

        result = await asyncio.to_thread(
            self._client.query,
            query,
            {
                'date_from': date_from,
                'date_to': date_to
            }
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            return [dict(zip(columns, row)) for row in rows]
        else:
            return []

    async def get_gender_distribution_statistics(self) -> Dict[str, Any]:
        query = f"""
            SELECT
                SUM(total_men) AS men_count,
                SUM(total_women) AS women_count,
                SUM(total_all) AS total_count,
                SUM(city_total) AS city_total,
                SUM(village_total) AS village_total,
                round(SUM(total_women) / total_count * 100, 2) AS women_percent,
                round(SUM(total_men) / total_count * 100, 2) AS men_percent
            FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.age_gender_distribution
        """

        result = await asyncio.to_thread(
            self._client.query,
            query
        )
        columns = result.column_names
        rows = result.result_rows

        if rows and rows[0][0] is not None:
            return dict(zip(columns, rows[0]))
        else:
            return {
                'men_count': 0,
                'women_count': 0,
                'total_count': 0,
                'women_percent': 0.0,
                'men_percent': 0.0
            }

    async def get_age_group_gender_distribution(self) -> List[Dict[str, Any]]:
        query = f"""
            SELECT
                age_group,
                SUM(total_men) AS men,
                SUM(total_women) AS women
            FROM (
                SELECT
                    age,
                    total_men,
                    total_women,
                    CASE
                        WHEN age BETWEEN 0 AND 4 THEN '0–4'
                        WHEN age BETWEEN 5 AND 9 THEN '5–9'
                        WHEN age BETWEEN 10 AND 14 THEN '10–14'
                        WHEN age BETWEEN 15 AND 19 THEN '15–19'
                        WHEN age BETWEEN 20 AND 24 THEN '20–24'
                        WHEN age BETWEEN 25 AND 29 THEN '25–29'
                        WHEN age BETWEEN 30 AND 34 THEN '30–34'
                        WHEN age BETWEEN 35 AND 39 THEN '35–39'
                        WHEN age BETWEEN 40 AND 44 THEN '40–44'
                        WHEN age BETWEEN 45 AND 49 THEN '45–49'
                        WHEN age BETWEEN 50 AND 54 THEN '50–54'
                        WHEN age BETWEEN 55 AND 59 THEN '55–59'
                        WHEN age BETWEEN 60 AND 64 THEN '60–64'
                        WHEN age BETWEEN 65 AND 69 THEN '65–69'
                        WHEN age BETWEEN 70 AND 74 THEN '70–74'
                        WHEN age BETWEEN 75 AND 79 THEN '75–79'
                        ELSE '80+'
                    END AS age_group
                FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.age_gender_distribution
            )
            GROUP BY age_group
            ORDER BY
                CASE age_group
                    WHEN '0–4' THEN 1
                    WHEN '5–9' THEN 2
                    WHEN '10–14' THEN 3
                    WHEN '15–19' THEN 4
                    WHEN '20–24' THEN 5
                    WHEN '25–29' THEN 6
                    WHEN '30–34' THEN 7
                    WHEN '35–39' THEN 8
                    WHEN '40–44' THEN 9
                    WHEN '45–49' THEN 10
                    WHEN '50–54' THEN 11
                    WHEN '55–59' THEN 12
                    WHEN '60–64' THEN 13
                    WHEN '65–69' THEN 14
                    WHEN '70–74' THEN 15
                    WHEN '75–79' THEN 16
                    WHEN '80+' THEN 17
                END
        """

        result = await asyncio.to_thread(
            self._client.query,
            query
        )
        columns = result.column_names
        rows = result.result_rows

        if rows:
            return [dict(zip(columns, row)) for row in rows]
        else:
            return []

    async def get_country_distribution_statistics(self) -> Dict[str, Any]:
        query = f"""
            SELECT
                round(total_kaz / grand_total * 100, 2) AS kazakhstan_percent,
                round(total_rus / grand_total * 100, 2) AS russia_percent,
                round(total_bel / grand_total * 100, 2) AS belarus_percent,
                round(total_kyr / grand_total * 100, 2) AS kyrgyzstan_percent,
                round(total_arm / grand_total * 100, 2) AS armenia_percent,
                round(total_oth / grand_total * 100, 2) AS other_countries_percent
            FROM (
                SELECT
                    sum(kazakhstan_count) AS total_kaz,
                    sum(russia_count) AS total_rus,
                    sum(belarus_count) AS total_bel,
                    sum(kyrgyzstan_count) AS total_kyr,
                    sum(armenia_count) AS total_arm,
                    sum(other_countries_count) AS total_oth,
                    sum(kazakhstan_count) + sum(russia_count) + sum(belarus_count)
                    + sum(kyrgyzstan_count) + sum(armenia_count) + sum(other_countries_count) AS grand_total
                FROM {project_settings.clickhouse.CLICKHOUSE_DATABASE}.medical_area_stats
            ) AS t
        """

        result = await asyncio.to_thread(
            self._client.query,
            query
        )
        columns = result.column_names
        rows = result.result_rows

        if rows and rows[0][0] is not None:
            return dict(zip(columns, rows[0]))
        else:
            return {
                'kazakhstan_percent': 0.0,
                'russia_percent': 0.0,
                'belarus_percent': 0.0,
                'kyrgyzstan_percent': 0.0,
                'armenia_percent': 0.0,
                'other_countries_percent': 0.0
            }
