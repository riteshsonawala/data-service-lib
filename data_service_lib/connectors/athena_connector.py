import time
from typing import Any, Dict, Optional
import pandas as pd
from pyathena import connect
from pyathena.pandas.cursor import PandasCursor
from ..core.models import DatasetMetadata, QueryResult, DataSourceType
from .base import BaseConnector, ConnectorFactory


class AthenaConnector(BaseConnector):
    def __init__(self, metadata: DatasetMetadata):
        super().__init__(metadata)
        self.s3_staging_dir = self.connection_props.s3_staging_dir
        self.region = self.connection_props.region or 'us-east-1'
        self.work_group = self.connection_props.work_group or 'primary'
        self.catalog_name = self.connection_props.catalog_name or 'AwsDataCatalog'
        self.database = self.connection_props.database

    def connect(self) -> None:
        try:
            self._connection = connect(
                s3_staging_dir=self.s3_staging_dir,
                region_name=self.region,
                work_group=self.work_group,
                catalog_name=self.catalog_name,
                schema_name=self.database,
                cursor_class=PandasCursor
            )
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Athena: {str(e)}")

    def disconnect(self) -> None:
        if self._connection:
            self._connection.close()
            self._connection = None

    def query(self, query_str: str, params: Optional[Dict[str, Any]] = None) -> QueryResult:
        if not self._connection:
            self.connect()

        start_time = time.time()
        try:
            cursor = self._connection.cursor()

            if params:
                query_str = self._format_query_with_params(query_str, params)

            df = cursor.execute(query_str).as_pandas()

            execution_time = (time.time() - start_time) * 1000

            return QueryResult(
                success=True,
                data=df,
                columns=list(df.columns) if not df.empty else None,
                row_count=len(df),
                execution_time_ms=execution_time,
                query_id=cursor.query_id if hasattr(cursor, 'query_id') else None
            )
        except Exception as e:
            return QueryResult(
                success=False,
                error=str(e),
                execution_time_ms=(time.time() - start_time) * 1000
            )

    def test_connection(self) -> bool:
        try:
            self.connect()
            cursor = self._connection.cursor()
            cursor.execute("SELECT 1")
            self.disconnect()
            return True
        except Exception:
            return False

    def _format_query_with_params(self, query_str: str, params: Dict[str, Any]) -> str:
        for key, value in params.items():
            if isinstance(value, str):
                query_str = query_str.replace(f"{{{key}}}", f"'{value}'")
            else:
                query_str = query_str.replace(f"{{{key}}}", str(value))
        return query_str

    def _build_sample_query(self, limit: int) -> str:
        if self.metadata.table_name:
            if '.' in self.metadata.table_name:
                return f"SELECT * FROM {self.metadata.table_name} LIMIT {limit}"
            else:
                return f"SELECT * FROM {self.database}.{self.metadata.table_name} LIMIT {limit}"
        return super()._build_sample_query(limit)

    def get_table_schema(self, table_name: Optional[str] = None) -> QueryResult:
        table = table_name or self.metadata.table_name
        if not table:
            return QueryResult(success=False, error="No table name provided")

        query = f"DESCRIBE {self.database}.{table}"
        return self.query(query)

    def list_tables(self) -> QueryResult:
        query = f"SHOW TABLES IN {self.database}"
        return self.query(query)


ConnectorFactory.register(DataSourceType.ATHENA, AthenaConnector)