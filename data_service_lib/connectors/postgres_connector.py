import time
from typing import Any, Dict, Optional
import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
from ..core.models import DatasetMetadata, QueryResult, DataSourceType
from .base import BaseConnector, ConnectorFactory


class PostgresConnector(BaseConnector):
    def __init__(self, metadata: DatasetMetadata):
        super().__init__(metadata)
        self.host = self.connection_props.host
        self.port = self.connection_props.port or 5432
        self.database = self.connection_props.database
        self.username = self.connection_props.username
        self.password = self.connection_props.password
        self.schema = self.connection_props.schema or 'public'

    def connect(self) -> None:
        try:
            self._connection = psycopg2.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.username,
                password=self.password,
                options=f'-c search_path={self.schema}'
            )
        except Exception as e:
            raise ConnectionError(f"Failed to connect to PostgreSQL: {str(e)}")

    def disconnect(self) -> None:
        if self._connection:
            self._connection.close()
            self._connection = None

    def query(self, query_str: str, params: Optional[Dict[str, Any]] = None) -> QueryResult:
        if not self._connection:
            self.connect()

        start_time = time.time()
        cursor = None
        try:
            cursor = self._connection.cursor(cursor_factory=RealDictCursor)

            if params:
                cursor.execute(query_str, params)
            else:
                cursor.execute(query_str)

            if cursor.description:
                rows = cursor.fetchall()
                df = pd.DataFrame(rows)
            else:
                df = pd.DataFrame()
                self._connection.commit()

            execution_time = (time.time() - start_time) * 1000

            return QueryResult(
                success=True,
                data=df,
                columns=list(df.columns) if not df.empty else None,
                row_count=len(df),
                execution_time_ms=execution_time
            )
        except Exception as e:
            if self._connection:
                self._connection.rollback()
            return QueryResult(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000
            )
        finally:
            if cursor:
                cursor.close()

    def test_connection(self) -> bool:
        try:
            self.connect()
            cursor = self._connection.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
            self.disconnect()
            return True
        except Exception:
            return False

    def execute_transaction(self, queries: list, params_list: Optional[list] = None) -> QueryResult:
        if not self._connection:
            self.connect()

        cursor = None
        start_time = time.time()
        try:
            cursor = self._connection.cursor()

            for i, query in enumerate(queries):
                params = params_list[i] if params_list and i < len(params_list) else None
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)

            self._connection.commit()

            return QueryResult(
                success=True,
                execution_time_ms=(time.time() - start_time) * 1000
            )
        except Exception as e:
            self._connection.rollback()
            return QueryResult(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000
            )
        finally:
            if cursor:
                cursor.close()

    def get_table_schema(self, table_name: Optional[str] = None) -> QueryResult:
        table = table_name or self.metadata.table_name
        if not table:
            return QueryResult(success=False, error="No table name provided")

        query = """
        SELECT
            column_name,
            data_type,
            is_nullable,
            column_default,
            character_maximum_length
        FROM information_schema.columns
        WHERE table_schema = %s AND table_name = %s
        ORDER BY ordinal_position
        """
        return self.query(query, [self.schema, table])

    def list_tables(self) -> QueryResult:
        query = """
        SELECT
            table_name,
            table_type
        FROM information_schema.tables
        WHERE table_schema = %s
        ORDER BY table_name
        """
        return self.query(query, [self.schema])

    def _build_sample_query(self, limit: int) -> str:
        if self.metadata.table_name:
            return f'SELECT * FROM "{self.schema}"."{self.metadata.table_name}" LIMIT {limit}'
        return super()._build_sample_query(limit)


ConnectorFactory.register(DataSourceType.POSTGRES, PostgresConnector)