from enum import Enum


class ExamStatus(str, Enum):
    PASSED = "Допуск"
    FAILED = "Недопуск"


class RejectionReason(str, Enum):
    TEMPERATURE = "Температура"
    ALCOHOL = "Алкоголь"
    BLOOD_PRESSURE = "АД"
    SPO2 = "SpO2"
