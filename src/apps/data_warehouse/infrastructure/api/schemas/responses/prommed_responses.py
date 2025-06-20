from datetime import date
from pydantic import BaseModel


class HealthExamStatisticsItemSchema(BaseModel):
    date_of_check: date
    total_exams: int
    total_reject: int
    reject_percent: float
    passed_percent: float
    rejection_reason: str | None
    reason_count: int
    reason_percent: float
