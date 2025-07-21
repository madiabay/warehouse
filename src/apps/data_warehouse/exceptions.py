from src.shared.exceptions import ApplicationError


class ExcelFileParsingError(ApplicationError):
    pass


class InvalidExcelFormatError(ApplicationError):
    pass


class DataValidationError(ApplicationError):
    pass


class ClickHouseInsertError(ApplicationError):
    pass
