from typing import Dict, Optional
from datetime import date, datetime
from pydantic import BaseModel, Field, validator

from src.apps.data_warehouse.domain.enums import ExamStatus, RejectionReason


class CreateEmployeeSchema(BaseModel):
    iin: str = Field(..., alias="ИИН", description="ИИН сотрудника")
    full_name: str = Field(..., alias="ФИО", description="ФИО сотрудника", min_length=1)
    birth_date: date = Field(..., alias="Год рождения", description="Дата рождения")
    employee_number: str = Field(..., alias="Табельный номер", description="Табельный номер")
    job_title: str = Field(..., alias="Должность, профессия", description="Должность")
    department_name: str = Field(..., alias="Цех, участок, подразделение", description="Подразделение")
    branch_name: str = Field(..., alias="Наименование филиала", description="Наименование филиала")
    enterprise_name: str = Field(..., alias="Наименование предприятия", description="Наименование предприятия")
    
    class Config:
        populate_by_name = True
    
    @classmethod
    def get_all_aliases(cls) -> Dict[str, str]:
        """Get all field aliases as {field_name: alias}."""
        aliases = {}
        for field_name, field_info in cls.model_fields.items():
            if field_info.alias:
                aliases[field_name] = field_info.alias
            else:
                aliases[field_name] = field_name
        return aliases
    
    @validator('iin')
    def validate_iin(cls, v):
        # Add leading zeros to make the string 12 digits long
        iin_str = str(v).zfill(12)
        
        if not iin_str.isdigit():
            raise ValueError('ИИН должен содержать только цифры')
        
        if len(iin_str) != 12:
            raise ValueError('ИИН должен содержать 12 цифр')
        
        return iin_str
    
    @validator('birth_date', pre=True)
    def parse_birth_date(cls, value):
        if isinstance(value, date):
            return value
        try:
            return datetime.strptime(value, "%d.%m.%Y").date()
        except (TypeError, ValueError):
            raise ValueError("Дата рождения должна быть в формате ДД.ММ.ГГГГ")
    
    @validator('employee_number')
    def validate_employee_number(cls, v):
        return str(v)


class CreateEmployeeHealthMetricSchema(BaseModel):
    iin: str = Field(..., alias="ИИН", description="ИИН сотрудника")
    body_temperature: float = Field(..., alias="Температура", description="Температура тела", ge=35.0, le=42.0)
    alcohol_level: float = Field(..., alias="Алкоголь", description="Уровень алкоголя", ge=0.0)
    blood_pressure_upper: int = Field(..., alias="АД верх", description="Верхнее давление", ge=70, le=250)
    blood_pressure_lower: int = Field(..., alias="Ад низ", description="Нижнее давление", ge=40, le=150)
    spo2: int = Field(..., alias="SpO2", description="Сатурация кислорода", ge=70, le=100)
    exam_date: date = Field(..., alias="Дата прохождения осмотра", description="Дата осмотра")
    exam_status: ExamStatus = Field(..., alias="Итог осмотра", description="Результат осмотра")
    rejection_reason: Optional[RejectionReason] = Field(
        None,
        alias="Причина недопуска",
        description="Причина недопуска в случае неудовлетворительного результата"
    )

    class Config:
        populate_by_name = True
    
    @classmethod
    def get_all_aliases(cls) -> Dict[str, str]:
        """Get all field aliases as {field_name: alias}."""
        aliases = {}
        for field_name, field_info in cls.model_fields.items():
            if field_info.alias:
                aliases[field_name] = field_info.alias
            else:
                aliases[field_name] = field_name
        return aliases
    
    @validator('iin')
    def validate_iin(cls, v):
        # Add leading zeros to make the string 12 digits long
        iin_str = str(v).zfill(12)
        
        if not iin_str.isdigit():
            raise ValueError('ИИН должен содержать только цифры')
        
        if len(iin_str) != 12:
            raise ValueError('ИИН должен содержать 12 цифр')
        
        return iin_str
    
    @validator('exam_date', pre=True)
    def parse_exam_date(cls, value):
        if isinstance(value, date):
            return value
        try:
            return datetime.strptime(value, "%d.%m.%Y").date()
        except (TypeError, ValueError):
            raise ValueError("Дата прохождения осмотра должна быть в формате ДД.ММ.ГГГГ")
