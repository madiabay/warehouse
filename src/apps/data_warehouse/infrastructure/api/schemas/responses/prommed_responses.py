from pydantic import BaseModel
from typing import List, Optional
from datetime import date


class HealthExamStatisticsItemSchema(BaseModel):
    total_checks: int
    rejection_percent: float
    approval_percent: float
    arterial_pressure_rejection_percent: float
    temperature_rejection_percent: float
    alcohol_rejection_percent: float
    spo2_rejection_percent: float


class TopRejectedEmployeeSchema(BaseModel):
    full_name: str
    total_rejections: int


class RejectedEmployeeSchema(BaseModel):
    full_name: str
    job_title: str
    department_name: str
    date_of_check: date
    rejection_reason: Optional[str] = None


class RejectionReasonStatisticsSchema(BaseModel):
    rejection_reason: str
    rejection_reason_count: int
    rejection_reason_percentage: float


class RejectionStatisticsResponseSchema(BaseModel):
    total_rejections: int
    rejection_reasons: List[RejectionReasonStatisticsSchema]


class DepartmentRejectionStatisticsSchema(BaseModel):
    department_name: str
    department_rejection_count: int
    department_rejection_percentage: float


class DailyRejectionStatisticsSchema(BaseModel):
    date_of_check: date
    date_of_check_count: int
