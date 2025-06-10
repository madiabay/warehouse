import pandas as pd
from abc import ABC, abstractmethod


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
