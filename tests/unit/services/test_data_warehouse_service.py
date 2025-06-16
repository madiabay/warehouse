import pytest
from unittest.mock import patch
from datetime import date
from src.apps.data_warehouse.exceptions import ClickHouseInsertError


@pytest.mark.asyncio
async def test_import_excel_data_success(
    data_warehouse_service,
    mock_excel_file,
    sample_excel_data,
    mock_clickhouse_repository
):
    """Test successful import of Excel data"""
    # Mock the excel parsing and validation
    with patch.object(data_warehouse_service._excel_service, 'parse_excel_file', return_value=sample_excel_data):
        with patch.object(data_warehouse_service._excel_service, 'validate_dataframe_rows', return_value=(sample_excel_data, sample_excel_data)):
            
            result = await data_warehouse_service.import_excel_data(mock_excel_file)
            
            # Verify that both repositories were called
            assert mock_clickhouse_repository.insert_dataframes.call_count == 2
            
            # Check the result message
            assert "Inserted 1 employee records and 1 health metric records" in result


@pytest.mark.asyncio
async def test_import_excel_data_empty_dataframes(
    data_warehouse_service,
    mock_excel_file,
    sample_excel_data,
    mock_clickhouse_repository
):
    """Test import with empty DataFrames"""
    import pandas as pd
    empty_df = pd.DataFrame()
    
    with patch.object(data_warehouse_service._excel_service, 'parse_excel_file', return_value=sample_excel_data):
        with patch.object(data_warehouse_service._excel_service, 'validate_dataframe_rows', return_value=(empty_df, empty_df)):
            
            result = await data_warehouse_service.import_excel_data(mock_excel_file)
            
            # Repository should not be called for empty dataframes
            mock_clickhouse_repository.insert_dataframes.assert_not_called()
            
            # Check the result message
            assert "Inserted 0 employee records and 0 health metric records" in result


@pytest.mark.asyncio
async def test_import_excel_data_parsing_error(
    data_warehouse_service,
    mock_excel_file,
    mock_clickhouse_repository
):
    """Test import with Excel parsing error"""
    with patch.object(data_warehouse_service._excel_service, 'parse_excel_file', side_effect=Exception("Parsing failed")):
        
        with pytest.raises(ClickHouseInsertError) as exc_info:
            await data_warehouse_service.import_excel_data(mock_excel_file)
        
        assert exc_info.value.status_code == 500
        assert "Unexpected error during import" in exc_info.value.detail
        assert "Parsing failed" in exc_info.value.detail
        
        # Repository should not be called
        mock_clickhouse_repository.insert_dataframes.assert_not_called()


@pytest.mark.asyncio
async def test_import_excel_data_validation_error(
    data_warehouse_service,
    mock_excel_file,
    sample_excel_data,
):
    """Test import with validation error"""
    with patch.object(data_warehouse_service._excel_service, 'parse_excel_file', return_value=sample_excel_data):
        with patch.object(data_warehouse_service._excel_service, 'validate_dataframe_rows', side_effect=Exception("Validation failed")):
            
            with pytest.raises(ClickHouseInsertError) as exc_info:
                await data_warehouse_service.import_excel_data(mock_excel_file)
            
            assert exc_info.value.status_code == 500
            assert "Unexpected error during import" in exc_info.value.detail
            assert "Validation failed" in exc_info.value.detail


@pytest.mark.asyncio
async def test_import_excel_data_clickhouse_error(
    data_warehouse_service,
    mock_excel_file,
    sample_excel_data,
    mock_clickhouse_repository
):
    """Test import with ClickHouse insertion error"""
    mock_clickhouse_repository.insert_dataframes.side_effect = Exception("ClickHouse connection failed")
    
    with patch.object(data_warehouse_service._excel_service, 'parse_excel_file', return_value=sample_excel_data):
        with patch.object(data_warehouse_service._excel_service, 'validate_dataframe_rows', return_value=(sample_excel_data, sample_excel_data)):
            
            with pytest.raises(ClickHouseInsertError) as exc_info:
                await data_warehouse_service.import_excel_data(mock_excel_file)
            
            assert exc_info.value.status_code == 500
            assert "Unexpected error during import" in exc_info.value.detail
            assert "ClickHouse connection failed" in exc_info.value.detail


@pytest.mark.asyncio
async def test_import_excel_data_custom_batch_size(
    data_warehouse_service,
    mock_excel_file,
    sample_excel_data,
    mock_clickhouse_repository
):
    """Test import with custom batch size"""
    with patch.object(data_warehouse_service._excel_service, 'parse_excel_file', return_value=sample_excel_data):
        with patch.object(data_warehouse_service._excel_service, 'validate_dataframe_rows', return_value=(sample_excel_data, sample_excel_data)):
            
            await data_warehouse_service.import_excel_data(mock_excel_file, batch_size=500)
            
            # Verify that insert_dataframes was called with custom batch_size
            calls = mock_clickhouse_repository.insert_dataframes.call_args_list
            assert len(calls) == 2
            for call in calls:
                assert call.kwargs['batch_size'] == 500


@pytest.mark.asyncio
async def test_import_excel_data_only_employees(
    data_warehouse_service,
    mock_excel_file,
    sample_excel_data,
    mock_clickhouse_repository
):
    """Test import when only employee data is valid"""
    import pandas as pd
    empty_df = pd.DataFrame()
    
    with patch.object(data_warehouse_service._excel_service, 'parse_excel_file', return_value=sample_excel_data):
        with patch.object(data_warehouse_service._excel_service, 'validate_dataframe_rows', return_value=(sample_excel_data, empty_df)):
            
            result = await data_warehouse_service.import_excel_data(mock_excel_file)
            
            # Only one call for employees
            assert mock_clickhouse_repository.insert_dataframes.call_count == 1
            
            # Check the result message
            assert "Inserted 1 employee records and 0 health metric records" in result


@pytest.mark.asyncio
async def test_import_excel_data_only_health_metrics(
    data_warehouse_service,
    mock_excel_file,
    sample_excel_data,
    mock_clickhouse_repository
):
    """Test import when only health metrics data is valid"""
    import pandas as pd
    empty_df = pd.DataFrame()
    
    with patch.object(data_warehouse_service._excel_service, 'parse_excel_file', return_value=sample_excel_data):
        with patch.object(data_warehouse_service._excel_service, 'validate_dataframe_rows', return_value=(empty_df, sample_excel_data)):
            
            result = await data_warehouse_service.import_excel_data(mock_excel_file)
            
            # Only one call for health metrics
            assert mock_clickhouse_repository.insert_dataframes.call_count == 1
            
            # Check the result message
            assert "Inserted 0 employee records and 1 health metric records" in result


@pytest.mark.asyncio
async def test_get_prommed_exam_statistics_success(
    data_warehouse_service,
    mock_clickhouse_repository,
    sample_statistics_data
):
    """Test successful retrieval of prommed exam statistics"""
    mock_clickhouse_repository.get_prommed_exam_statistics.return_value = sample_statistics_data
    
    date_from = date(2024, 1, 1)
    date_to = date(2024, 1, 31)
    
    result = await data_warehouse_service.get_prommed_exam_statistics(date_from, date_to)
    
    mock_clickhouse_repository.get_prommed_exam_statistics.assert_called_once_with(
        date_from=date_from,
        date_to=date_to
    )
    
    assert result == sample_statistics_data
    assert len(result) == 2
    assert result[0]['total_exams'] == 100
    assert result[0]['reject_percent'] == 5.0


@pytest.mark.asyncio
async def test_get_prommed_exam_statistics_repository_error(
    data_warehouse_service,
    mock_clickhouse_repository
):
    """Test statistics retrieval with repository error"""
    mock_clickhouse_repository.get_prommed_exam_statistics.side_effect = Exception("Database error")
    
    date_from = date(2024, 1, 1)
    date_to = date(2024, 1, 31)
    
    with pytest.raises(Exception, match="Database error"):
        await data_warehouse_service.get_prommed_exam_statistics(date_from, date_to) 