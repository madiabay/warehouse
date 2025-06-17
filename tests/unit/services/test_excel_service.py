import pytest
import pandas as pd
from src.apps.data_warehouse.exceptions import (
    ExcelFileParsingError,
    DataValidationError,
)


@pytest.mark.asyncio
async def test_parse_excel_file_success(excel_service, mock_excel_file):
    """Test successful parsing of Excel file"""
    df = await excel_service.parse_excel_file(mock_excel_file)
    
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert 'ИИН' in df.columns
    assert 'ФИО' in df.columns


@pytest.mark.asyncio
async def test_parse_excel_file_empty_file(excel_service, mock_empty_excel_file):
    """Test parsing of empty Excel file raises exception"""
    with pytest.raises(ExcelFileParsingError) as exc_info:
        await excel_service.parse_excel_file(mock_empty_excel_file)
    
    assert exc_info.value.status_code == 400
    assert "Failed to read the Excel file" in exc_info.value.detail


@pytest.mark.asyncio
async def test_parse_excel_file_invalid_format(excel_service, mock_invalid_excel_file):
    """Test parsing of invalid Excel file format raises exception"""
    with pytest.raises(ExcelFileParsingError) as exc_info:
        await excel_service.parse_excel_file(mock_invalid_excel_file)
    
    assert exc_info.value.status_code == 400
    assert "Failed to read the Excel file" in exc_info.value.detail


def test_validate_dataframe_rows_success(excel_service, sample_excel_data):
    """Test successful validation of DataFrame rows"""
    employees_df, health_metrics_df = excel_service.validate_dataframe_rows(sample_excel_data)
    
    assert isinstance(employees_df, pd.DataFrame)
    assert isinstance(health_metrics_df, pd.DataFrame)
    assert len(employees_df) == 1
    assert len(health_metrics_df) == 1
    
    # Check employee data
    employee_row = employees_df.iloc[0]
    assert employee_row['iin'] == '123456789012'
    assert employee_row['full_name'] == 'Иванов Иван Иванович'
    assert employee_row['employee_number'] == 'EMP001'
    
    # Check health metrics data
    health_row = health_metrics_df.iloc[0]
    assert health_row['iin'] == '123456789012'
    assert health_row['body_temperature'] == 36.6
    assert health_row['exam_status'] == 'Допуск'


def test_validate_dataframe_rows_missing_column(excel_service):
    """Test validation with missing required column"""
    incomplete_data = pd.DataFrame({
        'ИИН': ['123456789012'],
        'ФИО': ['Иванов Иван Иванович'],
        # Missing other required columns
    })
    
    with pytest.raises(DataValidationError) as exc_info:
        excel_service.validate_dataframe_rows(incomplete_data)
    
    assert exc_info.value.status_code == 400
    assert "Required column is missing" in exc_info.value.detail


def test_validate_dataframe_rows_invalid_data(excel_service, invalid_excel_data):
    """Test validation with invalid data formats"""
    with pytest.raises(DataValidationError) as exc_info:
        excel_service.validate_dataframe_rows(invalid_excel_data)
    
    assert exc_info.value.status_code == 400
    assert "Validation failed" in exc_info.value.detail


def test_validate_dataframe_rows_empty_dataframe(excel_service):
    """Test validation of empty DataFrame"""
    empty_df = pd.DataFrame()
    
    employees_df, health_metrics_df = excel_service.validate_dataframe_rows(empty_df)
    
    assert employees_df.empty
    assert health_metrics_df.empty
