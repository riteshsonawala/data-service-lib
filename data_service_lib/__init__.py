from .client import DataServiceClient
from .catalog.catalog_service import (
    CatalogService,
    CatalogProvider,
    InMemoryCatalogProvider,
    FileCatalogProvider
)
from .core.models import (
    Dataset,
    DatasetMetadata,
    ConnectionProperties,
    DataSourceType,
    QueryResult,
    CatalogEntry
)
from .connectors.base import BaseConnector, ConnectorFactory
from .connectors.athena_connector import AthenaConnector
from .connectors.s3_connector import S3Connector
from .connectors.postgres_connector import PostgresConnector

__version__ = "0.1.0"

__all__ = [
    "DataServiceClient",
    "CatalogService",
    "CatalogProvider",
    "InMemoryCatalogProvider",
    "FileCatalogProvider",
    "Dataset",
    "DatasetMetadata",
    "ConnectionProperties",
    "DataSourceType",
    "QueryResult",
    "CatalogEntry",
    "BaseConnector",
    "ConnectorFactory",
    "AthenaConnector",
    "S3Connector",
    "PostgresConnector",
]