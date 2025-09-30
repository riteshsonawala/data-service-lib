import json
from data_service_lib import (
    DataServiceClient,
    InMemoryCatalogProvider,
    FileCatalogProvider,
    DataSourceType
)


def main():
    catalog_data = {
        "datasets": [
            {
                "id": "sales_data_athena",
                "name": "Sales Data",
                "description": "Historical sales data from 2020-2024",
                "tenant_id": "tenant_123",
                "metadata": {
                    "dataset_id": "sales_data_athena",
                    "dataset_name": "Sales Data",
                    "description": "Historical sales data",
                    "source_type": "athena",
                    "connection_properties": {
                        "region": "us-east-1",
                        "database": "analytics_db",
                        "work_group": "primary",
                        "s3_staging_dir": "s3://my-athena-results/staging/",
                        "catalog_name": "AwsDataCatalog"
                    },
                    "table_name": "sales_fact",
                    "tags": ["sales", "finance", "historical"],
                    "owner": "data_team",
                    "is_active": True,
                    "sample_query": "SELECT * FROM analytics_db.sales_fact WHERE year = 2024 LIMIT 10"
                }
            },
            {
                "id": "customer_data_postgres",
                "name": "Customer Data",
                "description": "Customer master data",
                "tenant_id": "tenant_123",
                "metadata": {
                    "dataset_id": "customer_data_postgres",
                    "dataset_name": "Customer Data",
                    "source_type": "postgres",
                    "connection_properties": {
                        "host": "postgres.example.com",
                        "port": 5432,
                        "database": "customers_db",
                        "schema": "public",
                        "username": "readonly_user",
                        "password": "secure_password"
                    },
                    "table_name": "customers",
                    "tags": ["customers", "master_data"],
                    "owner": "customer_team",
                    "is_active": True
                }
            },
            {
                "id": "logs_data_s3",
                "name": "Application Logs",
                "description": "Application logs stored in S3",
                "tenant_id": "tenant_123",
                "metadata": {
                    "dataset_id": "logs_data_s3",
                    "dataset_name": "Application Logs",
                    "source_type": "s3",
                    "connection_properties": {
                        "bucket": "my-app-logs",
                        "prefix": "app-logs/2024/",
                        "region": "us-east-1"
                    },
                    "tags": ["logs", "operational"],
                    "owner": "ops_team",
                    "is_active": True
                }
            }
        ]
    }

    catalog_provider = InMemoryCatalogProvider(catalog_data)

    client = DataServiceClient(catalog_provider)

    print("1. Discovering available datasets for tenant_123:")
    datasets = client.discover_datasets(tenant_id="tenant_123")
    for ds in datasets:
        print(f"   - {ds.dataset_name} ({ds.source_type}): {ds.description}")

    print("\n2. Searching for sales-related datasets:")
    search_results = client.search_datasets("sales", tags=["sales"])
    for result in search_results:
        print(f"   - Found: {result.dataset_name}")

    print("\n3. Getting datasets by type (PostgreSQL):")
    postgres_datasets = client.get_datasets_by_type(DataSourceType.POSTGRES)
    for ds in postgres_datasets:
        print(f"   - {ds.dataset_name}")

    print("\n4. Testing connection to a dataset:")
    if client.test_connection("customer_data_postgres"):
        print("   ✓ Connection successful")
    else:
        print("   ✗ Connection failed")

    print("\n5. Querying a dataset:")
    try:
        result = client.query_dataset(
            "sales_data_athena",
            query="SELECT product_id, SUM(amount) as total_sales FROM sales_fact GROUP BY product_id LIMIT 5"
        )
        if result.success:
            print(f"   Query executed successfully! Returned {result.row_count} rows")
            print(f"   Columns: {result.columns}")
            print(f"   Execution time: {result.execution_time_ms}ms")
    except Exception as e:
        print(f"   Query failed: {e}")

    print("\n6. Getting sample data:")
    try:
        sample = client.get_sample_data("customer_data_postgres", limit=5)
        if sample.success:
            print(f"   Retrieved {sample.row_count} sample rows")
    except Exception as e:
        print(f"   Failed to get sample: {e}")

    print("\n7. Using with context manager:")
    with DataServiceClient(catalog_provider) as client:
        datasets = client.discover_datasets()
        print(f"   Found {len(datasets)} datasets")

    print("\n8. Simplified query execution:")
    try:
        df = client.execute_sql(
            "sales_data_athena",
            "SELECT * FROM sales_fact WHERE amount > 1000 LIMIT 10"
        )
        print(f"   Retrieved DataFrame with shape: {df.shape}")
    except Exception as e:
        print(f"   Query failed: {e}")

    client.disconnect()
    print("\nAll connections closed.")


def example_with_file_catalog():
    with open("catalog.json", "w") as f:
        catalog_data = {
            "datasets": [
                {
                    "id": "dataset_001",
                    "name": "Product Inventory",
                    "description": "Real-time product inventory data",
                    "metadata": {
                        "dataset_id": "dataset_001",
                        "dataset_name": "Product Inventory",
                        "source_type": "postgres",
                        "connection_properties": {
                            "host": "inventory-db.example.com",
                            "database": "inventory",
                            "username": "reader",
                            "password": "password123"
                        },
                        "table_name": "products",
                        "tags": ["inventory", "products"],
                        "is_active": True
                    }
                }
            ]
        }
        json.dump(catalog_data, f, indent=2)

    catalog_provider = FileCatalogProvider("catalog.json")
    client = DataServiceClient(catalog_provider)

    datasets = client.discover_datasets()
    print(f"\nFile-based catalog loaded with {len(datasets)} datasets")

    catalog_provider.refresh()
    print("Catalog refreshed from file")


if __name__ == "__main__":
    main()
    example_with_file_catalog()