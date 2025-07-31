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


class MedicalAreaStatisticsSchema(BaseModel):
    medical_area_name: str
    count_by_medical_area: int


class PatientAttachmentChangesStatisticsSchema(BaseModel):
    total_patient_attachment_changes: int


class PatientAttachmentChangeItemSchema(BaseModel):
    iin: str
    full_name: str
    gender: str
    detachment_date: date
    medical_organization: Optional[str] = None


class GenderDistributionStatisticsSchema(BaseModel):
    men_count: int
    women_count: int
    total_count: int
    city_total: int
    village_total: int
    women_percent: float
    men_percent: float


class AgeGroupGenderDistributionSchema(BaseModel):
    age_group: str
    men: int
    women: int


class CountryDistributionStatisticsSchema(BaseModel):
    kazakhstan_percent: float
    russia_percent: float
    belarus_percent: float
    kyrgyzstan_percent: float
    armenia_percent: float
    other_countries_percent: float
