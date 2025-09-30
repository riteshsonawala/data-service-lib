from typing import Optional, List, Dict, Any, Union
import pandas as pd
from .catalog.catalog_service import CatalogService, CatalogProvider
from .connectors.base import ConnectorFactory, BaseConnector
from .core.models import QueryResult, DataSourceType, CatalogEntry, Dataset


class DataServiceClient:
    def __init__(self, catalog_provider: CatalogProvider):
        self.catalog_service = CatalogService(catalog_provider)
        self._active_connectors: Dict[str, BaseConnector] = {}

    def discover_datasets(self, tenant_id: Optional[str] = None) -> List[CatalogEntry]:
        return self.catalog_service.discover_datasets(tenant_id)

    def search_datasets(self, query: str, tags: Optional[List[str]] = None) -> List[CatalogEntry]:
        return self.catalog_service.search(query, tags)

    def get_datasets_by_type(self, source_type: DataSourceType) -> List[CatalogEntry]:
        return self.catalog_service.get_datasets_by_type(source_type)

    def connect_to_dataset(self, dataset_id: str) -> BaseConnector:
        if dataset_id in self._active_connectors:
            return self._active_connectors[dataset_id]

        dataset = self.catalog_service.get_dataset_info(dataset_id)
        if not dataset:
            raise ValueError(f"Dataset {dataset_id} not found in catalog")

        connector = ConnectorFactory.create(dataset.metadata)
        connector.connect()
        self._active_connectors[dataset_id] = connector
        return connector

    def query_dataset(
        self,
        dataset_id: str,
        query: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None
    ) -> QueryResult:
        dataset = self.catalog_service.get_dataset_info(dataset_id)
        if not dataset:
            raise ValueError(f"Dataset {dataset_id} not found in catalog")

        if not query:
            if dataset.metadata.query_template:
                query = dataset.metadata.query_template
            elif dataset.metadata.table_name:
                query = f"SELECT * FROM {dataset.metadata.table_name} LIMIT 1000"
            else:
                raise ValueError("No query provided and no default query available")

        connector = self.connect_to_dataset(dataset_id)
        return connector.query(query, params)

    def get_sample_data(self, dataset_id: str, limit: int = 10) -> QueryResult:
        connector = self.connect_to_dataset(dataset_id)
        return connector.get_sample_data(limit)

    def disconnect(self, dataset_id: Optional[str] = None):
        if dataset_id:
            if dataset_id in self._active_connectors:
                self._active_connectors[dataset_id].disconnect()
                del self._active_connectors[dataset_id]
        else:
            for connector in self._active_connectors.values():
                connector.disconnect()
            self._active_connectors.clear()

    def execute_sql(self, dataset_id: str, sql: str, params: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        result = self.query_dataset(dataset_id, sql, params)
        if result.success:
            return result.data
        else:
            raise Exception(f"Query failed: {result.error}")

    def test_connection(self, dataset_id: str) -> bool:
        try:
            connector = self.connect_to_dataset(dataset_id)
            return connector.test_connection()
        except Exception:
            return False

    def get_dataset_info(self, dataset_id: str) -> Optional[Dataset]:
        return self.catalog_service.get_dataset_info(dataset_id)

    def list_supported_sources(self) -> List[DataSourceType]:
        return ConnectorFactory.list_supported_types()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()