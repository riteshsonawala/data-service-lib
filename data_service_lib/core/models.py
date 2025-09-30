from typing import Dict, Any, Optional, List
from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime


class DataSourceType(str, Enum):
    ATHENA = "athena"
    S3 = "s3"
    POSTGRES = "postgres"
    REDSHIFT = "redshift"
    SNOWFLAKE = "snowflake"
    BIGQUERY = "bigquery"


class ConnectionProperties(BaseModel):
    host: Optional[str] = None
    port: Optional[int] = None
    database: Optional[str] = None
    schema: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    region: Optional[str] = None
    bucket: Optional[str] = None
    prefix: Optional[str] = None
    work_group: Optional[str] = None
    s3_staging_dir: Optional[str] = None
    catalog_name: Optional[str] = None
    role_arn: Optional[str] = None
    additional_properties: Dict[str, Any] = Field(default_factory=dict)


class DatasetMetadata(BaseModel):
    dataset_id: str
    dataset_name: str
    description: Optional[str] = None
    source_type: DataSourceType
    connection_properties: ConnectionProperties
    table_name: Optional[str] = None
    query_template: Optional[str] = None
    schema_info: Optional[Dict[str, Any]] = None
    tags: List[str] = Field(default_factory=list)
    owner: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    is_active: bool = True
    access_level: str = "read"
    sample_query: Optional[str] = None


class Dataset(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    metadata: DatasetMetadata
    catalog_id: Optional[str] = None
    tenant_id: Optional[str] = None


class QueryResult(BaseModel):
    success: bool
    data: Optional[Any] = None
    columns: Optional[List[str]] = None
    row_count: Optional[int] = None
    execution_time_ms: Optional[float] = None
    error: Optional[str] = None
    query_id: Optional[str] = None


class CatalogEntry(BaseModel):
    dataset_id: str
    dataset_name: str
    description: Optional[str] = None
    source_type: DataSourceType
    tags: List[str] = Field(default_factory=list)
    owner: Optional[str] = None
    last_updated: Optional[datetime] = None
    is_available: bool = True