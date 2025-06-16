import pytest
import pandas as pd
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import date

from src.apps.data_warehouse.infrastructure.repositories.clickhouse_repository import ClickHouseRepositoryImpl
from src.apps.data_warehouse.exceptions import ClickHouseInsertError
from src.core.settings import project_settings


@pytest.mark.asyncio
async def test_insert_dataframes_success(
    mock_clickhouse_client,
    mock_logger,
    sample_excel_data
):
    """Test successful insertion of DataFrame into ClickHouse"""
    repository = ClickHouseRepositoryImpl(mock_clickhouse_client, mock_logger)
    table_name = f"{project_settings.clickhouse.CLICKHOUSE_DATABASE}.employees"
    
    with patch('asyncio.get_event_loop') as mock_get_loop:
        mock_loop = MagicMock()
        mock_get_loop.return_value = mock_loop
        mock_loop.run_in_executor = AsyncMock()
        
        await repository.insert_dataframes(sample_excel_data, table_name)
        
        # Check that run_in_executor was called with correct method and table name
        mock_loop.run_in_executor.assert_called_once()
        call_args = mock_loop.run_in_executor.call_args[0]
        assert call_args[0] is None  # executor
        assert call_args[1] == mock_clickhouse_client.insert_df  # function
        assert call_args[2] == table_name  # table name
        # DataFrame is passed as third argument, we just check it's not None
        assert call_args[3] is not None
        
        mock_logger.info.assert_called_once()


@pytest.mark.asyncio
async def test_insert_dataframes_empty_dataframe(
    mock_clickhouse_client,
    mock_logger
):
    """Test insertion of empty DataFrame"""
    repository = ClickHouseRepositoryImpl(mock_clickhouse_client, mock_logger)
    empty_df = pd.DataFrame()
    table_name = f"{project_settings.clickhouse.CLICKHOUSE_DATABASE}.employees"
    
    await repository.insert_dataframes(empty_df, table_name)
    
    mock_clickhouse_client.insert_df.assert_not_called()
    mock_logger.info.assert_not_called()


@pytest.mark.asyncio
async def test_insert_dataframes_batch_processing(
    mock_clickhouse_client,
    mock_logger
):
    """Test batch processing of large DataFrame"""
    # Create a DataFrame with more than batch_size records
    large_data = pd.DataFrame({
        'id': range(1, 2501),  # 2500 records
        'name': [f'Name_{i}' for i in range(1, 2501)]
    })
    
    repository = ClickHouseRepositoryImpl(mock_clickhouse_client, mock_logger)
    table_name = f"{project_settings.clickhouse.CLICKHOUSE_DATABASE}.employees"
    batch_size = 1000
    
    with patch('asyncio.get_event_loop') as mock_get_loop:
        mock_loop = MagicMock()
        mock_get_loop.return_value = mock_loop
        mock_loop.run_in_executor = AsyncMock()
        
        await repository.insert_dataframes(large_data, table_name, batch_size)
        
        # Should be called 3 times (1000, 1000, 500)
        assert mock_loop.run_in_executor.call_count == 3
        mock_logger.info.assert_called_once()


@pytest.mark.asyncio
async def test_insert_dataframes_error(
    mock_clickhouse_client,
    mock_logger,
    sample_excel_data
):
    """Test error handling during DataFrame insertion"""
    repository = ClickHouseRepositoryImpl(mock_clickhouse_client, mock_logger)
    table_name = f"{project_settings.clickhouse.CLICKHOUSE_DATABASE}.employees"
    
    with patch('asyncio.get_event_loop') as mock_get_loop:
        mock_loop = MagicMock()
        mock_get_loop.return_value = mock_loop
        mock_loop.run_in_executor = AsyncMock(side_effect=Exception("ClickHouse error"))
        
        with pytest.raises(ClickHouseInsertError) as exc_info:
            await repository.insert_dataframes(sample_excel_data, table_name)
        
        assert exc_info.value.status_code == 500
        assert "Error inserting data into ClickHouse" in exc_info.value.detail
        assert "ClickHouse error" in exc_info.value.detail
        mock_logger.error.assert_called_once()


@pytest.mark.asyncio
async def test_check_connection_success(
    mock_clickhouse_client,
    mock_logger
):
    """Test successful connection check"""
    repository = ClickHouseRepositoryImpl(mock_clickhouse_client, mock_logger)
    
    with patch('asyncio.get_event_loop') as mock_get_loop:
        mock_loop = MagicMock()
        mock_get_loop.return_value = mock_loop
        mock_loop.run_in_executor = AsyncMock(return_value=None)
        
        result = await repository.check_connection()
        
        assert result is True
        mock_loop.run_in_executor.assert_called_once_with(
            None,
            mock_clickhouse_client.command,
            "SELECT 1"
        )
        mock_logger.info.assert_called_once_with("Connection to ClickHouse successfully verified")


@pytest.mark.asyncio
async def test_check_connection_failure(
    mock_clickhouse_client,
    mock_logger
):
    """Test failed connection check"""
    repository = ClickHouseRepositoryImpl(mock_clickhouse_client, mock_logger)
    
    with patch('asyncio.get_event_loop') as mock_get_loop:
        mock_loop = MagicMock()
        mock_get_loop.return_value = mock_loop
        mock_loop.run_in_executor = AsyncMock(side_effect=Exception("Connection failed"))
        
        result = await repository.check_connection()
        
        assert result is False
        mock_logger.error.assert_called_once()


@pytest.mark.asyncio
async def test_get_prommed_exam_statistics_success(
    mock_clickhouse_client,
    mock_logger,
    sample_statistics_data
):
    """Test successful retrieval of prommed exam statistics"""
    repository = ClickHouseRepositoryImpl(mock_clickhouse_client, mock_logger)
    
    # Mock the query result
    mock_result = MagicMock()
    mock_result.column_names = [
        'exam_date', 'total_exams', 'total_reject', 'reject_percent',
        'passed_percent', 'rejection_reason', 'reason_count', 'reason_percent'
    ]
    mock_result.result_rows = [
        (date(2024, 1, 15), 100, 5, 5.0, 95.0, 'Повышенная температура', 3, 60.0),
        (date(2024, 1, 15), 100, 5, 5.0, 95.0, 'Повышенное давление', 2, 40.0)
    ]
    
    with patch('asyncio.get_event_loop') as mock_get_loop:
        mock_loop = MagicMock()
        mock_get_loop.return_value = mock_loop
        mock_loop.run_in_executor = AsyncMock(return_value=mock_result)
        
        date_from = date(2024, 1, 1)
        date_to = date(2024, 1, 31)
        
        result = await repository.get_prommed_exam_statistics(date_from, date_to)
        
        # Verify the query was called with correct parameters
        mock_loop.run_in_executor.assert_called_once()
        call_args = mock_loop.run_in_executor.call_args
        assert call_args[0][1] == mock_clickhouse_client.query
        assert 'date_from' in call_args[0][3]
        assert 'date_to' in call_args[0][3]
        assert call_args[0][3]['date_from'] == date_from
        assert call_args[0][3]['date_to'] == date_to
        
        # Verify the result structure
        assert len(result) == 2
        assert result[0]['exam_date'] == date(2024, 1, 15)
        assert result[0]['total_exams'] == 100
        assert result[0]['rejection_reason'] == 'Повышенная температура'
        assert result[1]['rejection_reason'] == 'Повышенное давление'


@pytest.mark.asyncio
async def test_get_prommed_exam_statistics_with_date_range(
    mock_clickhouse_client,
    mock_logger
):
    """Test statistics query with specific date range"""
    repository = ClickHouseRepositoryImpl(mock_clickhouse_client, mock_logger)
    
    mock_result = MagicMock()
    mock_result.column_names = ['exam_date', 'total_exams']
    mock_result.result_rows = [(date(2024, 1, 15), 50)]
    
    with patch('asyncio.get_event_loop') as mock_get_loop:
        mock_loop = MagicMock()
        mock_get_loop.return_value = mock_loop
        mock_loop.run_in_executor = AsyncMock(return_value=mock_result)
        
        date_from = date(2024, 1, 15)
        date_to = date(2024, 1, 15)
        
        result = await repository.get_prommed_exam_statistics(date_from, date_to)
        
        # Verify the query parameters
        call_args = mock_loop.run_in_executor.call_args
        query_params = call_args[0][3]
        assert query_params['date_from'] == date_from
        assert query_params['date_to'] == date_to
        
        # Verify the result
        assert len(result) == 1
        assert result[0]['exam_date'] == date(2024, 1, 15)
        assert result[0]['total_exams'] == 50


@pytest.mark.asyncio
async def test_get_prommed_exam_statistics_empty_result(
    mock_clickhouse_client,
    mock_logger
):
    """Test statistics query with empty result"""
    repository = ClickHouseRepositoryImpl(mock_clickhouse_client, mock_logger)
    
    mock_result = MagicMock()
    mock_result.column_names = []
    mock_result.result_rows = []
    
    with patch('asyncio.get_event_loop') as mock_get_loop:
        mock_loop = MagicMock()
        mock_get_loop.return_value = mock_loop
        mock_loop.run_in_executor = AsyncMock(return_value=mock_result)
        
        date_from = date(2024, 1, 1)
        date_to = date(2024, 1, 31)
        
        result = await repository.get_prommed_exam_statistics(date_from, date_to)
        
        assert result == []
