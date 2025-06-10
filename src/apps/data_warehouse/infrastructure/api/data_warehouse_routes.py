from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from src.apps.data_warehouse.container import DataWarehouseContainer
from src.apps.data_warehouse.services.data_warehouse_service import DataWarehouseService

data_warehouse_router = APIRouter()


@data_warehouse_router.post("/import-excel")
@inject
async def parse_excel_file(
    file: UploadFile = File(..., description="Excel file for parsing"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
):
    # Check file type
    if not file.filename or not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=400,
            detail="Accepts only Excel files (.xlsx, .xls)"
        )
    
    try:
        message = await data_warehouse_service.import_excel_data(file=file)
        return JSONResponse(content={"message": message})
    
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )
