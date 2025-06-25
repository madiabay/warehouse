from typing import List, Dict, Any

from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware


def FastAPIResource(
    routers: List[Dict[str, Any]],
    project_name: str,
    project_version: str,
    api_prefix: str,
    debug: bool,
    enable_docs: bool,
    backend_cors_origins: List[str],
) -> FastAPI:
    app = FastAPI(
        title=project_name,
        version=project_version,
        debug=debug,
        root_path="/data-warehouse-service",
        openapi_url="/openapi.json" if enable_docs else None,
        docs_url="/docs" if enable_docs else None,
    )

    # CORS
    if backend_cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=backend_cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # Routers
    for router_dict in routers:
        router: APIRouter = router_dict["router"]
        tag = router_dict["tag"]
        app.include_router(router, prefix=api_prefix, tags=[tag])

    return app
