import uvicorn
from fastapi import FastAPI


async def uvicorn_server_resource(
        app: FastAPI,
        host: str,
        port: int,
        debug: bool):
    config = uvicorn.Config(
        app=app,
        host=host,
        port=port,
        log_level=debug if debug else "info",
        reload=False,
    )
    server = uvicorn.Server(config)
    await server.serve()
