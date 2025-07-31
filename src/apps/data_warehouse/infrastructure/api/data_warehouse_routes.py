from datetime import date
from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, Query
from fastapi.responses import JSONResponse
from typing import List, Optional, Callable, Awaitable

from src.apps.data_warehouse.container import DataWarehouseContainer
from src.apps.data_warehouse.services.data_warehouse_service import DataWarehouseService
from src.apps.data_warehouse.infrastructure.api.schemas.responses.prommed_responses import (
    HealthExamStatisticsItemSchema,
    TopRejectedEmployeeSchema,
    RejectedEmployeeSchema,
    RejectionStatisticsResponseSchema,
    DepartmentRejectionStatisticsSchema,
    DailyRejectionStatisticsSchema,
    MedicalAreaStatisticsSchema,
    PatientAttachmentChangesStatisticsSchema,
    PatientAttachmentChangeItemSchema,
    GenderDistributionStatisticsSchema,
    AgeGroupGenderDistributionSchema,
    CountryDistributionStatisticsSchema,
)
from src.shared.dependencies.check_user_permissions import check_user_permissions
from src.shared.dependencies.resources_map import AvailableResourcesEnum, AvailableScopesEnum

data_warehouse_router = APIRouter()


def validate_excel_file(file: UploadFile) -> None:
    """Validate that the uploaded file is an Excel file."""
    if not file.filename or not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(
            status_code=400,
            detail="Accepts only Excel files (.xlsx, .xls)"
        )


async def handle_excel_import(
    file: UploadFile,
    import_function: Callable[[UploadFile], Awaitable[str]]
) -> JSONResponse:
    """Handle Excel file import with common error handling."""
    validate_excel_file(file)

    try:
        message = await import_function(file)
        return JSONResponse(content={"message": message})
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Внутренняя ошибка сервера: {str(e)}"
        )


def get_read_permissions_dependency():
    """Get dependency for read permissions."""
    return Depends(
        check_user_permissions(
            resources=[
                {
                    "resource_name": AvailableResourcesEnum.DIAGRAMS,
                    "scopes": [AvailableScopesEnum.READ],
                },
                {
                    "resource_name": AvailableResourcesEnum.ANALYTICS_MODULE,
                }
            ],
        )
    )


def get_create_permissions_dependency():
    """Get dependency for create permissions."""
    return Depends(
        check_user_permissions(
            resources=[
                {
                    "resource_name": AvailableResourcesEnum.DIAGRAMS,
                    "scopes": [AvailableScopesEnum.CREATE],
                },
                {
                    "resource_name": AvailableResourcesEnum.ANALYTICS_MODULE,
                }
            ],
        )
    )


@data_warehouse_router.post("/import-excel")
@inject
async def parse_excel_file(
    file: UploadFile = File(..., description="Excel file for parsing"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_create_permissions_dependency(),
):
    return await handle_excel_import(file, data_warehouse_service.import_excel_data)


@data_warehouse_router.get("/general-statistics",
                           response_model=HealthExamStatisticsItemSchema)
@inject
async def get_general_statistics(
    date_from: date = Query(..., description="Date in format YYYY-MM-DD"),
    date_to: date = Query(..., description="Date in format YYYY-MM-DD"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> HealthExamStatisticsItemSchema:
    general_statistics = await data_warehouse_service.get_general_statistics(
        date_from=date_from,
        date_to=date_to
    )

    return HealthExamStatisticsItemSchema(
        total_checks=general_statistics['total_checks'],
        rejection_percent=general_statistics['rejection_percent'],
        approval_percent=general_statistics['approval_percent'],
        arterial_pressure_rejection_percent=general_statistics['arterial_pressure_rejection_percent'],
        temperature_rejection_percent=general_statistics['temperature_rejection_percent'],
        alcohol_rejection_percent=general_statistics['alcohol_rejection_percent'],
        spo2_rejection_percent=general_statistics['spo2_rejection_percent'])


@data_warehouse_router.get("/top-rejected-employees",
                           response_model=List[TopRejectedEmployeeSchema])
@inject
async def get_top_rejected_employees(
    date_from: date = Query(..., description="Date in format YYYY-MM-DD"),
    date_to: date = Query(..., description="Date in format YYYY-MM-DD"),
    department_name: Optional[str] = Query(None, description="Department name (optional)"),
    limit: int = Query(10, description="Limit for results (default 10)"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> List[TopRejectedEmployeeSchema]:
    top_rejected_employees = await data_warehouse_service.get_top_rejected_employees(
        date_from=date_from,
        date_to=date_to,
        department_name=department_name,
        limit=limit
    )

    return [
        TopRejectedEmployeeSchema(
            full_name=employee['full_name'],
            total_rejections=employee['total_rejections']
        )
        for employee in top_rejected_employees
    ]


@data_warehouse_router.get("/list-rejected-employees",
                           response_model=List[RejectedEmployeeSchema])
@inject
async def get_list_rejected_employees(
    date_from: date = Query(..., description="Date in format YYYY-MM-DD"),
    date_to: date = Query(..., description="Date in format YYYY-MM-DD"),
    department_name: Optional[str] = Query(None, description="Department name (optional)"),
    limit: int = Query(10, description="Limit for results (default 10)"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> List[RejectedEmployeeSchema]:
    rejected_employees = await data_warehouse_service.get_list_rejected_employees(
        date_from=date_from,
        date_to=date_to,
        department_name=department_name,
        limit=limit
    )

    return [
        RejectedEmployeeSchema(
            full_name=employee['full_name'],
            job_title=employee['job_title'],
            department_name=employee['department_name'],
            date_of_check=employee['date_of_check'],
            rejection_reason=employee['rejection_reason']
        )
        for employee in rejected_employees
    ]


@data_warehouse_router.get("/rejection-reasons-statistics",
                           response_model=RejectionStatisticsResponseSchema)
@inject
async def get_rejection_reasons_statistics(
    date_from: date = Query(..., description="Date in format YYYY-MM-DD"),
    date_to: date = Query(..., description="Date in format YYYY-MM-DD"),
    department_name: Optional[str] = Query(None, description="Department name (optional)"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> RejectionStatisticsResponseSchema:
    rejection_stats = await data_warehouse_service.get_rejection_reasons_statistics(
        date_from=date_from,
        date_to=date_to,
        department_name=department_name
    )

    return RejectionStatisticsResponseSchema(
        total_rejections=rejection_stats['total_rejections'],
        rejection_reasons=rejection_stats['rejection_reasons']
    )


@data_warehouse_router.get("/department-rejections-statistics",
                           response_model=List[DepartmentRejectionStatisticsSchema])
@inject
async def get_department_rejections_statistics(
    date_from: date = Query(..., description="Date in format YYYY-MM-DD"),
    date_to: date = Query(..., description="Date in format YYYY-MM-DD"),
    department_name: Optional[str] = Query(None, description="Department name (optional)"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> List[DepartmentRejectionStatisticsSchema]:
    department_stats = await data_warehouse_service.get_department_rejections_statistics(
        date_from=date_from,
        date_to=date_to,
        department_name=department_name
    )

    return [
        DepartmentRejectionStatisticsSchema(
            department_name=dept['department_name'],
            department_rejection_count=dept['department_rejection_count'],
            department_rejection_percentage=dept['department_rejection_percentage']
        )
        for dept in department_stats
    ]


@data_warehouse_router.get("/daily-rejections-statistics",
                           response_model=List[DailyRejectionStatisticsSchema])
@inject
async def get_daily_rejections_statistics(
    date_from: date = Query(..., description="Date in format YYYY-MM-DD"),
    date_to: date = Query(..., description="Date in format YYYY-MM-DD"),
    department_name: Optional[str] = Query(None, description="Department name (optional)"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> List[DailyRejectionStatisticsSchema]:
    daily_stats = await data_warehouse_service.get_daily_rejections_statistics(
        date_from=date_from,
        date_to=date_to,
        department_name=department_name
    )

    return [
        DailyRejectionStatisticsSchema(
            date_of_check=day['date_of_check'],
            date_of_check_count=day['date_of_check_count']
        )
        for day in daily_stats
    ]


@data_warehouse_router.get("/departments", response_model=List[str])
@inject
async def get_all_departments(
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> List[str]:
    departments = await data_warehouse_service.get_all_departments()

    return [department['department_name'] for department in departments]


@data_warehouse_router.post("/import-age-gender-distribution-excel")
@inject
async def import_age_gender_distribution_excel(
    file: UploadFile = File(..., description="Excel file with age gender distribution data"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_create_permissions_dependency(),
):
    return await handle_excel_import(file, data_warehouse_service.import_age_gender_distribution_excel)


@data_warehouse_router.post("/import-patient-attachment-changes-excel")
@inject
async def import_patient_attachment_changes_excel(
    file: UploadFile = File(..., description="Excel file with patient attachments data"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_create_permissions_dependency(),
):
    return await handle_excel_import(file, data_warehouse_service.import_patient_attachment_changes_excel)


@data_warehouse_router.post("/import-medical-area-stats-excel")
@inject
async def import_medical_area_stats_excel(
    file: UploadFile = File(..., description="Excel file with medical area statistics data"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_create_permissions_dependency(),
):
    return await handle_excel_import(file, data_warehouse_service.import_medical_area_stats_excel)


@data_warehouse_router.get("/medical-area-statistics",
                           response_model=List[MedicalAreaStatisticsSchema])
@inject
async def get_medical_area_statistics(
    date_from: date = Query(..., description="Date in format YYYY-MM-DD"),
    date_to: date = Query(..., description="Date in format YYYY-MM-DD"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> List[MedicalAreaStatisticsSchema]:
    medical_area_stats = await data_warehouse_service.get_medical_area_statistics(
        date_from=date_from,
        date_to=date_to
    )

    return [
        MedicalAreaStatisticsSchema(
            medical_area_name=item['medical_area_name'],
            count_by_medical_area=item['count_by_medical_area']
        )
        for item in medical_area_stats
    ]


@data_warehouse_router.get("/patient-attachment-changes-statistics",
                           response_model=PatientAttachmentChangesStatisticsSchema)
@inject
async def get_patient_attachment_changes_statistics(
    date_from: date = Query(..., description="Date in format YYYY-MM-DD"),
    date_to: date = Query(..., description="Date in format YYYY-MM-DD"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> PatientAttachmentChangesStatisticsSchema:
    statistics = await data_warehouse_service.get_patient_attachment_changes_statistics(
        date_from=date_from,
        date_to=date_to
    )

    return PatientAttachmentChangesStatisticsSchema(
        total_patient_attachment_changes=statistics['total_patient_attachment_changes'])


@data_warehouse_router.get("/patient-attachment-changes-list",
                           response_model=List[PatientAttachmentChangeItemSchema])
@inject
async def get_patient_attachment_changes_list(
    date_from: date = Query(..., description="Date in format YYYY-MM-DD"),
    date_to: date = Query(..., description="Date in format YYYY-MM-DD"),
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> List[PatientAttachmentChangeItemSchema]:
    patient_attachment_changes = await data_warehouse_service.get_patient_attachment_changes_list(
        date_from=date_from,
        date_to=date_to
    )

    return [
        PatientAttachmentChangeItemSchema(
            iin=item['iin'],
            full_name=item['full_name'],
            gender=item['gender'],
            detachment_date=item['detachment_date'],
            medical_organization=item.get('medical_organization')
        )
        for item in patient_attachment_changes
    ]


@data_warehouse_router.get("/gender-distribution-statistics",
                           response_model=GenderDistributionStatisticsSchema)
@inject
async def get_gender_distribution_statistics(
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> GenderDistributionStatisticsSchema:
    statistics = await data_warehouse_service.get_gender_distribution_statistics()

    return GenderDistributionStatisticsSchema(
        men_count=statistics['men_count'],
        women_count=statistics['women_count'],
        total_count=statistics['total_count'],
        city_total=statistics['city_total'],
        village_total=statistics['village_total'],
        women_percent=statistics['women_percent'],
        men_percent=statistics['men_percent']
    )


@data_warehouse_router.get("/age-group-gender-distribution",
                           response_model=List[AgeGroupGenderDistributionSchema])
@inject
async def get_age_group_gender_distribution(
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> List[AgeGroupGenderDistributionSchema]:
    age_group_distribution = await data_warehouse_service.get_age_group_gender_distribution()

    return [
        AgeGroupGenderDistributionSchema(
            age_group=item['age_group'],
            men=item['men'],
            women=item['women']
        )
        for item in age_group_distribution
    ]


@data_warehouse_router.get("/country-distribution-statistics",
                           response_model=CountryDistributionStatisticsSchema)
@inject
async def get_country_distribution_statistics(
    data_warehouse_service: DataWarehouseService = Depends(
        Provide[DataWarehouseContainer.data_warehouse_service]
    ),
    _: None = get_read_permissions_dependency(),
) -> CountryDistributionStatisticsSchema:
    statistics = await data_warehouse_service.get_country_distribution_statistics()

    return CountryDistributionStatisticsSchema(
        kazakhstan_percent=statistics['kazakhstan_percent'],
        russia_percent=statistics['russia_percent'],
        belarus_percent=statistics['belarus_percent'],
        kyrgyzstan_percent=statistics['kyrgyzstan_percent'],
        armenia_percent=statistics['armenia_percent'],
        other_countries_percent=statistics['other_countries_percent']
    )
