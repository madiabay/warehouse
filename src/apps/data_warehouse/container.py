from dependency_injector import containers, providers
from clickhouse_connect.driver import Client
from src.core.logger import LoggerService

from src.apps.data_warehouse.infrastructure.repositories.clickhouse_repository import (
    ClickHouseRepositoryImpl,
)
from src.apps.data_warehouse.services.excel_service import ExcelService
from src.apps.data_warehouse.services.data_warehouse_service import DataWarehouseService


class DataWarehouseContainer(containers.DeclarativeContainer):
    """DI контейнер для Data Warehouse модуля."""

    wiring_config = containers.WiringConfiguration(
        packages=[
            "src.apps.data_warehouse.infrastructure.api",
        ]
    )

    # Dependencies from core DI-container
    logger = providers.Dependency(instance_of=LoggerService)
    clickhouse_client = providers.Dependency(instance_of=Client)

    # Repositories
    clickhouse_repository = providers.Singleton(
        ClickHouseRepositoryImpl,
        clickhouse_client=clickhouse_client,
        logger=logger,
    )

    # Services
    excel_service = providers.Singleton(
        ExcelService,
        logger=logger,
    )

    data_warehouse_service = providers.Factory(
        DataWarehouseService,
        excel_service=excel_service,
        clickhouse_repository=clickhouse_repository,
        logger=logger,
    )
