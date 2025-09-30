import time
import json
from typing import Any, Dict, Optional, List
import pandas as pd
import boto3
from io import StringIO, BytesIO
from ..core.models import DatasetMetadata, QueryResult, DataSourceType
from .base import BaseConnector, ConnectorFactory


class S3Connector(BaseConnector):
    def __init__(self, metadata: DatasetMetadata):
        super().__init__(metadata)
        self.bucket = self.connection_props.bucket
        self.prefix = self.connection_props.prefix or ""
        self.region = self.connection_props.region or 'us-east-1'
        self.role_arn = self.connection_props.role_arn
        self.s3_client = None

    def connect(self) -> None:
        try:
            if self.role_arn:
                sts_client = boto3.client('sts', region_name=self.region)
                assumed_role = sts_client.assume_role(
                    RoleArn=self.role_arn,
                    RoleSessionName='DataServiceLib'
                )
                credentials = assumed_role['Credentials']

                self.s3_client = boto3.client(
                    's3',
                    region_name=self.region,
                    aws_access_key_id=credentials['AccessKeyId'],
                    aws_secret_access_key=credentials['SecretAccessKey'],
                    aws_session_token=credentials['SessionToken']
                )
            else:
                self.s3_client = boto3.client('s3', region_name=self.region)

            self._connection = self.s3_client
        except Exception as e:
            raise ConnectionError(f"Failed to connect to S3: {str(e)}")

    def disconnect(self) -> None:
        self._connection = None
        self.s3_client = None

    def query(self, query_str: str, params: Optional[Dict[str, Any]] = None) -> QueryResult:
        if not self._connection:
            self.connect()

        start_time = time.time()
        try:
            if query_str.startswith("s3://"):
                key = query_str.replace(f"s3://{self.bucket}/", "")
            else:
                key = query_str

            if params and 'file_format' in params:
                file_format = params['file_format']
            else:
                file_format = self._infer_format(key)

            data = self._read_file(key, file_format, params)
            execution_time = (time.time() - start_time) * 1000

            if isinstance(data, pd.DataFrame):
                return QueryResult(
                    success=True,
                    data=data,
                    columns=list(data.columns),
                    row_count=len(data),
                    execution_time_ms=execution_time
                )
            else:
                return QueryResult(
                    success=True,
                    data=data,
                    execution_time_ms=execution_time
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
            self.s3_client.head_bucket(Bucket=self.bucket)
            return True
        except Exception:
            return False

    def _read_file(self, key: str, file_format: str, params: Optional[Dict[str, Any]] = None):
        response = self.s3_client.get_object(Bucket=self.bucket, Key=key)
        content = response['Body'].read()

        if file_format == 'csv':
            df = pd.read_csv(BytesIO(content))
            return df
        elif file_format == 'json':
            df = pd.read_json(BytesIO(content))
            return df
        elif file_format == 'parquet':
            df = pd.read_parquet(BytesIO(content))
            return df
        elif file_format == 'excel' or file_format in ['xlsx', 'xls']:
            df = pd.read_excel(BytesIO(content))
            return df
        else:
            return content.decode('utf-8')

    def _infer_format(self, key: str) -> str:
        if key.endswith('.csv'):
            return 'csv'
        elif key.endswith('.json'):
            return 'json'
        elif key.endswith('.parquet'):
            return 'parquet'
        elif key.endswith(('.xlsx', '.xls')):
            return 'excel'
        else:
            return 'text'

    def list_files(self, prefix: Optional[str] = None, max_keys: int = 1000) -> QueryResult:
        if not self._connection:
            self.connect()

        try:
            full_prefix = f"{self.prefix}/{prefix}" if prefix else self.prefix
            full_prefix = full_prefix.strip('/')

            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket,
                Prefix=full_prefix,
                MaxKeys=max_keys
            )

            files = []
            if 'Contents' in response:
                for obj in response['Contents']:
                    files.append({
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified'].isoformat(),
                    })

            df = pd.DataFrame(files) if files else pd.DataFrame()

            return QueryResult(
                success=True,
                data=df,
                columns=list(df.columns) if not df.empty else None,
                row_count=len(df)
            )
        except Exception as e:
            return QueryResult(success=False, error=str(e))

    def upload_file(self, local_path: str, s3_key: str) -> QueryResult:
        if not self._connection:
            self.connect()

        try:
            full_key = f"{self.prefix}/{s3_key}" if self.prefix else s3_key
            full_key = full_key.strip('/')

            self.s3_client.upload_file(local_path, self.bucket, full_key)

            return QueryResult(
                success=True,
                data={'uploaded': f"s3://{self.bucket}/{full_key}"}
            )
        except Exception as e:
            return QueryResult(success=False, error=str(e))

    def get_sample_data(self, limit: int = 10) -> QueryResult:
        list_result = self.list_files(max_keys=1)

        if list_result.success and list_result.row_count > 0:
            first_file = list_result.data.iloc[0]['key']
            result = self.query(first_file)

            if result.success and isinstance(result.data, pd.DataFrame):
                result.data = result.data.head(limit)
                result.row_count = len(result.data)

            return result
        else:
            return QueryResult(success=False, error="No files found in bucket")


ConnectorFactory.register(DataSourceType.S3, S3Connector)