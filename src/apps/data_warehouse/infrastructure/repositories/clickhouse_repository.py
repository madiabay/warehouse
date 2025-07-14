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
    
    async def get_general_statistics(self, date_from: date, date_to: date) -> Dict[str, Any]:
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

    async def get_top_rejected_employees(self, date_from: date, date_to: date, department_name: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        department_condition = ""
        query_params = {
            'check_status': ExamStatus.FAILED.value,
            'date_from': date_from, 
            'date_to': date_to,
            'limit': limit
        }
        
        if department_name:
            department_condition = "AND department_name = %(department_name)s"
            query_params['department_name'] = department_name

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
    
    async def get_list_rejected_employees(self, date_from: date, date_to: date, department_name: Optional[str] = None, limit: int = 10) -> List[Dict[str, Any]]:
        department_condition = ""
        query_params = {
            'check_status': ExamStatus.FAILED.value,
            'date_from': date_from, 
            'date_to': date_to,
            'limit': limit
        }
        
        if department_name:
            department_condition = "AND department_name = %(department_name)s"
            query_params['department_name'] = department_name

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
    
    async def get_rejection_reasons_statistics(self, date_from: date, date_to: date, department_name: Optional[str] = None) -> Dict[str, Any]:
        department_condition = ""
        query_params = {
            'check_status': ExamStatus.FAILED.value,
            'date_from': date_from, 
            'date_to': date_to
        }
        
        if department_name:
            department_condition = "AND department_name = %(department_name)s"
            query_params['department_name'] = department_name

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
    
    async def get_department_rejections_statistics(self, date_from: date, date_to: date, department_name: Optional[str] = None) -> List[Dict[str, Any]]:
        department_condition = ""
        query_params = {
            'check_status': ExamStatus.FAILED.value,
            'date_from': date_from, 
            'date_to': date_to
        }
        
        if department_name:
            department_condition = "AND department_name = %(department_name)s"
            query_params['department_name'] = department_name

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
    
    async def get_daily_rejections_statistics(self, date_from: date, date_to: date, department_name: Optional[str] = None) -> List[Dict[str, Any]]:
        department_condition = ""
        query_params = {
            'check_status': ExamStatus.FAILED.value,
            'date_from': date_from, 
            'date_to': date_to
        }
        
        if department_name:
            department_condition = "AND department_name = %(department_name)s"
            query_params['department_name'] = department_name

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
