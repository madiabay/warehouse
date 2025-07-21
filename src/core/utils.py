import inspect
from typing import Any, Awaitable, Dict, List, TypeVar

from dependency_injector import containers, providers
from src.apps.data_warehouse.infrastructure.api.data_warehouse_routes import data_warehouse_router
from src.shared.exception_handlers import application_error_handler, auth_service_error_handler, dependencies_error_handler
from src.shared.exceptions import ApplicationError, AuthServiceError, DependencyError

T = TypeVar("T")


async def asyncify(result: T | Awaitable[T]) -> T | Awaitable[T]:
    if inspect.isawaitable(result):
        return await result
    else:
        return result


def get_routers() -> List[Dict[str, Any]]:
    routers = [
        {
            "router": data_warehouse_router,
            "tag": ["Data Warehouse routes"],
        },
    ]

    return routers


def get_exception_handlers() -> List[Dict[str, Any]]:
    exception_handlers = [
        {"handler": application_error_handler, "error": ApplicationError},
        {"handler": auth_service_error_handler, "error": AuthServiceError},
        {"handler": dependencies_error_handler, "error": DependencyError},
    ]

    return exception_handlers


def wire_subcontainers(container: containers.Container) -> None:
    for provider in container.traverse(types=[providers.Container]):
        provider.wire()


def unwire_subcontainers(container: containers.Container) -> None:
    for provider in container.traverse(types=[providers.Container]):
        provider.unwire()
