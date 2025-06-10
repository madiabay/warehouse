import asyncio
from clickhouse_connect.driver import Client

from src.core.logger import LoggerService


class ClickHouseInitService:
    def __init__(
        self,
        clickhouse_client: Client,
        logger: LoggerService,
    ):
        self._client = clickhouse_client
        self._logger = logger

    async def initialize_database(self) -> None:
        try:
            self._logger.info("Начинаем инициализацию ClickHouse базы данных")
            # Создаем таблицы
            await self._create_tables()
            
            self._logger.info("Инициализация ClickHouse базы данных завершена успешно")
            
        except Exception as e:
            self._logger.error(f"Ошибка инициализации ClickHouse: {e}")
            raise

    async def _create_tables(self) -> None:
        """Создает все необходимые таблицы."""
        tables = [
            {
                "name": "employees",
                "query": """
                CREATE TABLE IF NOT EXISTS default.employees (
                    iin FixedString(12),
                    full_name String,
                    birth_date Date32,
                    employee_number String,
                    job_title String,
                    department_name String,
                    branch_name String,
                    enterprise_name String,
                    updated_at DateTime DEFAULT now()
                ) ENGINE = ReplacingMergeTree(updated_at)
                ORDER BY iin;
                """
            },
            {
                "name": "employee_health_metrics",
                "query": """
                CREATE TABLE IF NOT EXISTS default.employee_health_metrics (
                    iin FixedString(12),
                    body_temperature Float32,
                    alcohol_level Float32,
                    blood_pressure_upper UInt16,
                    blood_pressure_lower UInt16,
                    spo2 UInt8,
                    exam_date Date,
                    exam_status Enum8('Допуск' = 1, 'Недопуск' = 2)
                ) ENGINE = MergeTree()
                ORDER BY (iin, exam_date);
                """
            }
        ]

        for table in tables:
            try:
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    self._client.command,
                    table["query"]
                )
                self._logger.info(f"Таблица '{table['name']}' создана или уже существует")
                
            except Exception as e:
                self._logger.error(f"Ошибка создания таблицы '{table['name']}': {e}")
                raise
