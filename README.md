# Data Service Library

A Python library that simplifies data access for business users by providing a unified interface to discover and query datasets across multiple data sources (AWS Athena, S3, PostgreSQL, etc.).

## Features

- **Dataset Discovery**: Browse and search available datasets from a centralized catalog
- **Multiple Data Sources**: Support for AWS Athena, S3, PostgreSQL (extensible for more)
- **Simple API**: Easy-to-use interface for querying data without technical complexity
- **Connection Management**: Automatic handling of connection properties and credentials
- **Metadata-Driven**: Rich metadata support for datasets including tags, ownership, and descriptions

## Installation

```bash
pip install -e .
```

## Quick Start

```python
from data_service_lib import DataServiceClient, InMemoryCatalogProvider

# Initialize with catalog data
catalog_data = {
    "datasets": [{
        "id": "sales_data",
        "name": "Sales Data",
        "metadata": {
            "dataset_id": "sales_data",
            "dataset_name": "Sales Data",
            "source_type": "athena",
            "connection_properties": {
                "region": "us-east-1",
                "database": "analytics_db",
                "s3_staging_dir": "s3://my-results/"
            },
            "table_name": "sales_fact"
        }
    }]
}

# Create client
catalog = InMemoryCatalogProvider(catalog_data)
client = DataServiceClient(catalog)

# Discover datasets
datasets = client.discover_datasets()

# Query data
result = client.query_dataset("sales_data", "SELECT * FROM sales_fact LIMIT 10")
if result.success:
    df = result.data  # Returns pandas DataFrame
```

## Supported Data Sources

- **AWS Athena**: Query data in S3 using SQL
- **AWS S3**: Direct access to files (CSV, JSON, Parquet)
- **PostgreSQL**: Query relational databases
- More connectors can be added by extending `BaseConnector`

## Architecture

```
data_service_lib/
├── client.py           # Main client interface
├── catalog/            # Dataset catalog management
├── connectors/         # Data source connectors
│   ├── athena_connector.py
│   ├── s3_connector.py
│   └── postgres_connector.py
└── core/               # Core models and interfaces
```

## Usage Examples

See `examples/example_usage.py` for comprehensive examples.

## License

MIT