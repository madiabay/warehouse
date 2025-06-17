from src.shared.exceptions import BaseAppException


class ExcelFileParsingError(BaseAppException):
    pass


class InvalidExcelFormatError(BaseAppException):
    pass


class DataValidationError(BaseAppException):
    pass


class ClickHouseInsertError(BaseAppException):
    pass
