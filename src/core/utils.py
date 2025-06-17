import inspect
from typing import Any, Awaitable, Dict, List, TypeVar

from dependency_injector import containers, providers
from src.apps.data_warehouse.infrastructure.api.data_warehouse_routes import data_warehouse_router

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


def wire_subcontainers(container: containers.Container) -> None:
    for provider in container.traverse(types=[providers.Container]):
        provider.wire()


def unwire_subcontainers(container: containers.Container) -> None:
    for provider in container.traverse(types=[providers.Container]):
        provider.unwire()
