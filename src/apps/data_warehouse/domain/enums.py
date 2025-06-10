from enum import Enum

class ExamStatus(str, Enum):
    PASSED = "Допуск"
    FAILED = "Недопуск"
