import pytest
import io
import pandas as pd
from datetime import datetime, date
from unittest.mock import MagicMock, AsyncMock
from fastapi import UploadFile
from clickhouse_connect.driver import Client

from src.core.logger import LoggerService
from src.apps.data_warehouse.services.excel_service import ExcelService
from src.apps.data_warehouse.services.data_warehouse_service import DataWarehouseService


@pytest.fixture
def mock_logger(mocker) -> LoggerService:
    mock_logger = mocker.MagicMock(spec=LoggerService)
    mock_logger.info = MagicMock()
    mock_logger.warning = MagicMock()
    mock_logger.error = MagicMock()
    mock_logger.critical = MagicMock()
    return mock_logger


@pytest.fixture
def mock_clickhouse_client(mocker) -> Client:
    mock_client = mocker.MagicMock(spec=Client)
    mock_client.insert_df = MagicMock()
    mock_client.command = MagicMock()
    mock_client.query = MagicMock()
    return mock_client


@pytest.fixture
def mock_clickhouse_repository():
    mock_repo = MagicMock()
    mock_repo.insert_dataframes = AsyncMock()
    mock_repo.check_connection = AsyncMock(return_value=True)
    mock_repo.get_prommed_exam_statistics = AsyncMock()
    return mock_repo


@pytest.fixture
def excel_service():
    return ExcelService()


@pytest.fixture
def data_warehouse_service(excel_service, mock_clickhouse_repository):
    return DataWarehouseService(
        excel_service=excel_service,
        clickhouse_repository=mock_clickhouse_repository
    )


@pytest.fixture
def sample_excel_data():
    """Sample valid Excel data for testing"""
    data = {
        'ИИН': ['123456789012'],
        'ФИО': ['Иванов Иван Иванович'],
        'Год рождения': [datetime(1990, 1, 1).date()],
        'Табельный номер': ['EMP001'],
        'Должность, профессия': ['Инженер'],
        'Цех, участок, подразделение': ['IT Отдел'],
        'Наименование филиала': ['Головной офис'],
        'Наименование предприятия': ['ТОО "Компания"'],
        'Температура': [36.6],
        'Алкоголь': [0.0],
        'АД верх': [120],
        'Ад низ': [80],
        'SpO2': [98],
        'Дата прохождения осмотра': [datetime.now().date()],
        'Итог осмотра': ['Допуск'],
        'Причина недопуска': [None]
    }
    return pd.DataFrame(data)


@pytest.fixture
def invalid_excel_data():
    """Sample invalid Excel data for testing validation errors"""
    data = {
        'ИИН': ['invalid_iin'],  # Invalid IIN format
        'ФИО': [''],  # Empty name
        'Год рождения': [None],  # Missing birth date
        'Табельный номер': [''],  # Empty employee number
        'Должность, профессия': ['Инженер'],
        'Цех, участок, подразделение': ['IT Отдел'],
        'Наименование филиала': ['Головной офис'],
        'Наименование предприятия': ['ТОО "Компания"'],
        'Температура': ['invalid'],  # Invalid temperature
        'Алкоголь': [0.0],
        'АД верх': [120],
        'Ад низ': [80],
        'SpO2': [98],
        'Дата прохождения осмотра': [datetime.now().date()],
        'Итог осмотра': ['Допуск'],
        'Причина недопуска': [None]
    }
    return pd.DataFrame(data)


@pytest.fixture
def mock_excel_file(sample_excel_data):
    """Create a mock Excel file for testing"""
    excel_buffer = io.BytesIO()
    sample_excel_data.to_excel(excel_buffer, index=False, engine='openpyxl')
    excel_buffer.seek(0)
    
    mock_file = MagicMock(spec=UploadFile)
    mock_file.read = AsyncMock(return_value=excel_buffer.getvalue())
    mock_file.filename = "test_data.xlsx"
    
    return mock_file


@pytest.fixture
def mock_empty_excel_file():
    """Create a mock empty Excel file for testing"""
    empty_df = pd.DataFrame()
    excel_buffer = io.BytesIO()
    empty_df.to_excel(excel_buffer, index=False, engine='openpyxl')
    excel_buffer.seek(0)
    
    mock_file = MagicMock(spec=UploadFile)
    mock_file.read = AsyncMock(return_value=excel_buffer.getvalue())
    mock_file.filename = "empty_test_data.xlsx"
    
    return mock_file


@pytest.fixture
def mock_invalid_excel_file():
    """Create a mock invalid Excel file for testing"""
    mock_file = MagicMock(spec=UploadFile)
    mock_file.read = AsyncMock(return_value=b"invalid excel content")
    mock_file.filename = "invalid_file.xlsx"
    
    return mock_file


@pytest.fixture
def sample_statistics_data():
    """Sample statistics data for ClickHouse query results"""
    return [
        {
            'exam_date': date(2024, 1, 15),
            'total_exams': 100,
            'total_reject': 5,
            'reject_percent': 5.0,
            'passed_percent': 95.0,
            'rejection_reason': 'Повышенная температура',
            'reason_count': 3,
            'reason_percent': 60.0
        },
        {
            'exam_date': date(2024, 1, 15),
            'total_exams': 100,
            'total_reject': 5,
            'reject_percent': 5.0,
            'passed_percent': 95.0,
            'rejection_reason': 'Повышенное давление',
            'reason_count': 2,
            'reason_percent': 40.0
        }
    ]
