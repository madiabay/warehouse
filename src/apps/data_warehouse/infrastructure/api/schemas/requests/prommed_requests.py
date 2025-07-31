from typing import Dict, Optional
from datetime import date, datetime
from pydantic import BaseModel, Field, validator

from src.apps.data_warehouse.domain.enums import ExamStatus, RejectionReason


def validate_iin_common(v):
    """Common IIN validation logic."""
    # Add leading zeros to make the string 12 digits long
    iin_str = str(v).zfill(12)

    if not iin_str.isdigit():
        raise ValueError('ИИН должен содержать только цифры')

    if len(iin_str) != 12:
        raise ValueError('ИИН должен содержать 12 цифр')

    return iin_str


def parse_date_common(value, field_name: str = "Дата"):
    """Common date parsing logic."""
    if isinstance(value, date):
        return value
    if isinstance(value, datetime):
        return value.date()
    try:
        return datetime.strptime(str(value), "%d.%m.%Y").date()
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} должна быть в формате ДД.ММ.ГГГГ")


def parse_detachment_date_common(value):
    """Common detachment date parsing logic with multiple formats."""
    if isinstance(value, date):
        return value
    if isinstance(value, datetime):
        return value.date()
    try:
        # Try different date formats
        for fmt in ["%d.%m.%Y", "%Y-%m-%d"]:
            try:
                parsed_date = datetime.strptime(str(value), fmt).date()
                return parsed_date
            except (TypeError, ValueError):
                continue
        raise ValueError(
            "Дата открепления должна быть в формате ДД.ММ.ГГГГ или ГГГГ-ММ-ДД")
    except Exception:
        raise ValueError(
            "Дата открепления должна быть в формате ДД.ММ.ГГГГ или ГГГГ-ММ-ДД")


class CreatePrommedSchema(BaseModel):
    iin: str = Field(..., alias="ИИН", description="ИИН сотрудника")
    full_name: str = Field(...,
                           alias="ФИО",
                           description="ФИО сотрудника",
                           min_length=1)
    birth_date: date = Field(..., alias="Год рождения",
                             description="Дата рождения")
    employee_number: str = Field(...,
                                 alias="Табельный номер",
                                 description="Табельный номер")
    job_title: str = Field(...,
                           alias="Должность, профессия",
                           description="Должность")
    department_name: str = Field(...,
                                 alias="Цех, участок, подразделение",
                                 description="Подразделение")
    branch_name: str = Field(...,
                             alias="Наименование филиала",
                             description="Наименование филиала")
    enterprise_name: str = Field(...,
                                 alias="Наименование предприятия",
                                 description="Наименование предприятия")
    body_temperature: float = Field(...,
                                    alias="Температура",
                                    description="Температура тела",
                                    ge=35.0,
                                    le=42.0)
    alcohol_level: float = Field(...,
                                 alias="Алкоголь",
                                 description="Уровень алкоголя",
                                 ge=0.0)
    blood_pressure_upper: int = Field(...,
                                      alias="АД верх",
                                      description="Верхнее давление",
                                      ge=70,
                                      le=250)
    blood_pressure_lower: int = Field(...,
                                      alias="Ад низ",
                                      description="Нижнее давление",
                                      ge=40,
                                      le=150)
    spo2: int = Field(...,
                      alias="SpO2",
                      description="Сатурация кислорода",
                      ge=70,
                      le=100)
    date_of_check: date = Field(...,
                                alias="Дата прохождения осмотра",
                                description="Дата осмотра")
    check_status: ExamStatus = Field(...,
                                     alias="Итог осмотра",
                                     description="Результат осмотра")
    rejection_reason: Optional[RejectionReason] = Field(
        None,
        alias="Причина недопуска",
        description="Причина недопуска в случае неудовлетворительного результата")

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
        return validate_iin_common(v)

    @validator('birth_date', pre=True)
    def parse_birth_date(cls, value):
        return parse_date_common(value, "Дата рождения")

    @validator('date_of_check', pre=True)
    def parse_date_of_check(cls, value):
        return parse_date_common(value, "Дата прохождения осмотра")

    @validator('employee_number')
    def validate_employee_number(cls, v):
        return str(v)


class CreateAgeGenderDistributionSchema(BaseModel):
    age: int = Field(..., alias="Возраст", description="Возраст", ge=0, le=120)
    total_all: int = Field(..., alias="Всего", description="Всего", ge=0)
    total_men: int = Field(..., alias="Мужчины", description="Мужчины", ge=0)
    total_women: int = Field(..., alias="Женщины", description="Женщины", ge=0)
    city_total: int = Field(..., alias="Город Всего",
                            description="Город Всего", ge=0)
    city_men: int = Field(..., alias="Город Мужчины",
                          description="Город Мужчины", ge=0)
    city_women: int = Field(..., alias="Город Женщины",
                            description="Город Женщины", ge=0)
    village_total: int = Field(..., alias="Село Всего",
                               description="Село Всего", ge=0)
    village_men: int = Field(..., alias="Село Мужчины",
                             description="Село Мужчины", ge=0)
    village_women: int = Field(...,
                               alias="Село Женщины",
                               description="Село Женщины",
                               ge=0)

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

    @validator('total_all')
    def validate_total_all(cls, v, values):
        """Validate that total_all equals total_men + total_women"""
        if 'total_men' in values and 'total_women' in values:
            expected_total = values['total_men'] + values['total_women']
            if v != expected_total:
                raise ValueError(
                    f'Всего должно равняться сумме мужчин и женщин ({expected_total})')
        return v

    @validator('city_total')
    def validate_city_total(cls, v, values):
        """Validate that city_total equals city_men + city_women"""
        if 'city_men' in values and 'city_women' in values:
            expected_total = values['city_men'] + values['city_women']
            if v != expected_total:
                raise ValueError(
                    f'Город Всего должно равняться сумме город мужчин и город женщин ({expected_total})')
        return v

    @validator('village_total')
    def validate_village_total(cls, v, values):
        """Validate that village_total equals village_men + village_women"""
        if 'village_men' in values and 'village_women' in values:
            expected_total = values['village_men'] + values['village_women']
            if v != expected_total:
                raise ValueError(
                    f'Село Всего должно равняться сумме село мужчин и село женщин ({expected_total})')
        return v


class CreatePatientAttachmentsSchema(BaseModel):
    medical_area_name: str = Field(...,
                                   alias="Наименование врачебного участка",
                                   description="Название медицинской области",
                                   min_length=1)
    full_name: str = Field(...,
                           alias="ФИО",
                           description="ФИО пациента",
                           min_length=1)
    iin: str = Field(..., alias="ИИН", description="ИИН пациента")
    date_of_birth: date = Field(
        None,
        alias="Дата рождения",
        description="Дата рождения")
    gender: str = Field(..., alias="Пол", description="Пол пациента")
    detachment_date: date = Field(...,
                                  alias="Дата открепления",
                                  description="Дата открепления")
    address: str = Field(..., alias="Адрес", description="Адрес пациента")
    medical_organization_name: Optional[str] = Field(
        None,
        alias="Наименование МО, куда был прикреплен после открепления",
        description="Название медицинской организации")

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
        return validate_iin_common(v)

    @validator('date_of_birth', pre=True)
    def parse_date_of_birth(cls, value):
        return parse_date_common(value, "Дата рождения")

    @validator('detachment_date', pre=True)
    def parse_detachment_date(cls, value):
        return parse_detachment_date_common(value)

    @validator('gender')
    def validate_gender(cls, v):
        valid_genders = ['Мужской', 'Женский']
        if v not in valid_genders:
            raise ValueError(
                f'Пол должен быть одним из: {", ".join(valid_genders)}')
        return v

    @validator('medical_organization_name', pre=True)
    def validate_medical_organization_name(cls, v):
        """Convert empty string to None for medical_organization_name"""
        if v == '' or v is None:
            return None
        return v


class CreateMedicalAreaStatsSchema(BaseModel):
    medical_area_name: str = Field(...,
                                   alias="Наименование врачебного участка",
                                   description="Название врачебного участка",
                                   min_length=1)
    age: int = Field(..., alias="Возраст", description="Возраст", ge=0, le=120)
    total: int = Field(..., alias="Всего", description="Всего", ge=0)
    rural_population_total: int = Field(...,
                                        alias="Количество сельского населения",
                                        description="Количество сельского населения",
                                        ge=0)
    men_total: int = Field(..., alias="Мужчины", description="Мужчины", ge=0)
    rural_population_men: int = Field(...,
                                      alias="Количество сельского населения (мужчин)",
                                      description="Количество сельского населения (мужчин)",
                                      ge=0)
    women_total: int = Field(..., alias="Женщины", description="Женщины", ge=0)
    rural_population_women: int = Field(...,
                                        alias="Количество сельского населения (женщин)",
                                        description="Количество сельского населения (женщин)",
                                        ge=0)
    other_unknown: int = Field(..., alias="Прочее", description="Прочее", ge=0)
    kazakhstan_count: int = Field(...,
                                  alias="Казахстан",
                                  description="Казахстан",
                                  ge=0)
    russia_count: int = Field(..., alias="Россия", description="Россия", ge=0)
    belarus_count: int = Field(..., alias="Беларусь",
                               description="Беларусь", ge=0)
    kyrgyzstan_count: int = Field(...,
                                  alias="Кыргызстан",
                                  description="Кыргызстан",
                                  ge=0)
    armenia_count: int = Field(..., alias="Армения",
                               description="Армения", ge=0)
    other_countries_count: int = Field(...,
                                       alias="Другие",
                                       description="Другие",
                                       ge=0)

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

    @validator('total')
    def validate_total(cls, v, values):
        """Validate that total equals men_total + women_total + other_unknown"""
        if 'men_total' in values and 'women_total' in values and 'other_unknown' in values:
            expected_total = values['men_total'] + \
                values['women_total'] + values['other_unknown']
            if v != expected_total:
                raise ValueError(
                    f'Всего должно равняться сумме мужчин, женщин и прочих ({expected_total})')
        return v

    @validator('rural_population_total')
    def validate_rural_population_total(cls, v, values):
        """Validate that rural_population_total equals rural_population_men + rural_population_women"""
        if 'rural_population_men' in values and 'rural_population_women' in values:
            expected_total = values['rural_population_men'] + \
                values['rural_population_women']
            if v != expected_total:
                raise ValueError(
                    f'Количество сельского населения должно равняться сумме сельского населения мужчин и женщин ({expected_total})')
        return v
