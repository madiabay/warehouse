from datetime import date
from typing import List
from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, Query
from fastapi.responses import JSONResponse

from src.apps.data_warehouse.container import DataWarehouseContainer
from src.apps.data_warehouse.services.data_warehouse_service import DataWarehouseService
from src.apps.data_warehouse.infrastructure.api.schemas.responses.prommed_responses import HealthExamStatisticsItemSchema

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


@data_warehouse_router.get("/prommed-exam-statistics", response_model=List[HealthExamStatisticsItemSchema])
@inject
async def get_prommed_exam_statistics(
    date_from: date = Query(..., description="Date in format YYYY-MM-DD"),
    date_to: date = Query(..., description="Date in format YYYY-MM-DD"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
) -> List[HealthExamStatisticsItemSchema]:
    prommed_exam_statistics = await data_warehouse_service.get_prommed_exam_statistics(date_from=date_from, date_to=date_to)
    
    return [
        HealthExamStatisticsItemSchema(
            date_of_check=prommed_exam_statistic['date_of_check'],
            total_exams=prommed_exam_statistic['total_exams'],
            total_reject=prommed_exam_statistic['total_reject'],
            reject_percent=prommed_exam_statistic['reject_percent'],
            passed_percent=prommed_exam_statistic['passed_percent'],
            rejection_reason=prommed_exam_statistic['rejection_reason'],
            reason_count=prommed_exam_statistic['reason_count'],
            reason_percent=prommed_exam_statistic['reason_percent']
        )
        for prommed_exam_statistic in prommed_exam_statistics
    ]
