import pandas as pd
from abc import ABC, abstractmethod
from datetime import date
from typing import Optional, List, Dict, Any


class ClickHouseRepositoryInterface(ABC):

    @abstractmethod
    async def insert_dataframes(
        self,
        data: pd.DataFrame,
        table_name: str,
        batch_size: int = 1000
    ) -> None:
        pass

    @abstractmethod
    async def check_connection(self) -> bool:
        pass

    @abstractmethod
    async def get_all_departments(self) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def get_general_statistics(
            self, date_from: date, date_to: date) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def get_top_rejected_employees(self,
                                         date_from: date,
                                         date_to: date,
                                         department_name: Optional[str] = None,
                                         limit: int = 10) -> List[Dict[str,
                                                                       Any]]:
        pass

    @abstractmethod
    async def get_list_rejected_employees(self,
                                          date_from: date,
                                          date_to: date,
                                          department_name: Optional[str] = None,
                                          limit: int = 10) -> List[Dict[str,
                                                                        Any]]:
        pass

    @abstractmethod
    async def get_rejection_reasons_statistics(
            self, date_from: date, date_to: date, department_name: Optional[str] = None) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def get_department_rejections_statistics(
            self, date_from: date, date_to: date, department_name: Optional[str] = None) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def get_daily_rejections_statistics(
            self, date_from: date, date_to: date, department_name: Optional[str] = None) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def get_medical_area_statistics(
            self, date_from: date, date_to: date) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def get_patient_attachment_changes_statistics(
            self, date_from: date, date_to: date) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def get_patient_attachment_changes_list(
            self, date_from: date, date_to: date) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def get_gender_distribution_statistics(self) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def get_age_group_gender_distribution(self) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def get_country_distribution_statistics(self) -> Dict[str, Any]:
        pass
