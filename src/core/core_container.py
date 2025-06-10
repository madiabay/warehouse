from dependency_injector import containers, providers
from fastapi import FastAPI
from clickhouse_connect.driver import Client


from src.core.logger import LoggerService
from src.core.utils import get_routers
from src.core.settings import project_settings
from src.core.services.clickhouse_init_service import ClickHouseInitService
from src.core.resources.fastapi_resource import FastAPIResource
from src.core.resources.uvicorn_resource import uvicorn_server_resource
from src.core.resources.clickhouse_resourse import clickhouse_client_resource
from src.apps.data_warehouse.container import DataWarehouseContainer

class CoreContainer(containers.DeclarativeContainer):
    wiring_config = containers.WiringConfiguration(
        packages=[
            "src.apps.data_warehouse",
        ]
    )
    
    # Configuration
    config = providers.Configuration()

    # Logger
    logger = providers.Singleton(
        LoggerService,
        name="Data Warehouse Service Logger",
    )

    # Routers
    routers = providers.Callable(get_routers)

    # FastAPI app
    api_application: providers.Resource[FastAPI] = providers.Resource(
        FastAPIResource,
        routers=routers,
        # exception_handlers=exception_handlers,
        project_name=config.PROJECT_NAME,
        project_version=config.PROJECT_VERSION,
        api_prefix=config.API_PREFIX,
        debug=config.API_ENABLE_DOCS,
        enable_docs=config.API_ENABLE_DOCS,
        backend_cors_origins=config.BACKEND_CORS_ORIGINS,
    )

    # ASGI server
    api_server = providers.Resource(
        uvicorn_server_resource,
        app=api_application,
        host=config.APP_HOST,
        port=config.APP_PORT,
        debug=config.API_ENABLE_DOCS,
    )

    # ClickHouse client
    clickhouse_client: providers.Resource[Client] = providers.Resource(
        clickhouse_client_resource,
        host=project_settings.clickhouse.CLICKHOUSE_HOST,
        port=project_settings.clickhouse.CLICKHOUSE_PORT,
        database=project_settings.clickhouse.CLICKHOUSE_DATABASE,
        user=project_settings.clickhouse.CLICKHOUSE_USER,
        password=project_settings.clickhouse.CLICKHOUSE_PASSWORD,
        secure=project_settings.clickhouse.CLICKHOUSE_SECURE,
        logger=logger,
    )

    clickhouse_init_service = providers.Singleton(
        ClickHouseInitService,
        clickhouse_client=clickhouse_client,
        logger=logger,
    )

    data_warehouse_container = providers.Container(
        DataWarehouseContainer,
        logger=logger,
        clickhouse_client=clickhouse_client,
    )
