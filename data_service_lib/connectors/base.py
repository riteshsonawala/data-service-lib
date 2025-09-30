from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Union
import pandas as pd
from ..core.models import DatasetMetadata, QueryResult, DataSourceType


class BaseConnector(ABC):
    def __init__(self, metadata: DatasetMetadata):
        self.metadata = metadata
        self.connection_props = metadata.connection_properties
        self._connection = None

    @abstractmethod
    def connect(self) -> None:
        pass

    @abstractmethod
    def disconnect(self) -> None:
        pass

    @abstractmethod
    def query(self, query_str: str, params: Optional[Dict[str, Any]] = None) -> QueryResult:
        pass

    @abstractmethod
    def test_connection(self) -> bool:
        pass

    def get_sample_data(self, limit: int = 10) -> QueryResult:
        if self.metadata.sample_query:
            return self.query(self.metadata.sample_query)
        elif self.metadata.table_name:
            query = self._build_sample_query(limit)
            return self.query(query)
        else:
            return QueryResult(
                success=False,
                error="No sample query or table name available"
            )

    def _build_sample_query(self, limit: int) -> str:
        return f"SELECT * FROM {self.metadata.table_name} LIMIT {limit}"

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()


class ConnectorFactory:
    _connectors: Dict[DataSourceType, type] = {}

    @classmethod
    def register(cls, source_type: DataSourceType, connector_class: type):
        cls._connectors[source_type] = connector_class

    @classmethod
    def create(cls, metadata: DatasetMetadata) -> BaseConnector:
        connector_class = cls._connectors.get(metadata.source_type)
        if not connector_class:
            raise ValueError(f"No connector registered for {metadata.source_type}")
        return connector_class(metadata)

    @classmethod
    def list_supported_types(cls) -> list:
        return list(cls._connectors.keys())