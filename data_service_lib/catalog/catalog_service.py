from typing import List, Optional, Dict, Any
from abc import ABC, abstractmethod
import json
from pathlib import Path
from ..core.models import Dataset, DatasetMetadata, CatalogEntry, DataSourceType


class CatalogProvider(ABC):
    @abstractmethod
    def list_datasets(self, tenant_id: Optional[str] = None) -> List[CatalogEntry]:
        pass

    @abstractmethod
    def get_dataset_metadata(self, dataset_id: str) -> Optional[DatasetMetadata]:
        pass

    @abstractmethod
    def search_datasets(self, query: str, tags: Optional[List[str]] = None) -> List[CatalogEntry]:
        pass


class InMemoryCatalogProvider(CatalogProvider):
    def __init__(self, catalog_data: Optional[Dict[str, Any]] = None):
        self.datasets: Dict[str, Dataset] = {}
        if catalog_data:
            self._load_catalog(catalog_data)

    def _load_catalog(self, catalog_data: Dict[str, Any]):
        for dataset_dict in catalog_data.get("datasets", []):
            dataset = Dataset(**dataset_dict)
            self.datasets[dataset.id] = dataset

    def list_datasets(self, tenant_id: Optional[str] = None) -> List[CatalogEntry]:
        entries = []
        for dataset in self.datasets.values():
            if tenant_id and dataset.tenant_id != tenant_id:
                continue

            entry = CatalogEntry(
                dataset_id=dataset.id,
                dataset_name=dataset.name,
                description=dataset.description,
                source_type=dataset.metadata.source_type,
                tags=dataset.metadata.tags,
                owner=dataset.metadata.owner,
                last_updated=dataset.metadata.updated_at,
                is_available=dataset.metadata.is_active
            )
            entries.append(entry)

        return entries

    def get_dataset_metadata(self, dataset_id: str) -> Optional[DatasetMetadata]:
        dataset = self.datasets.get(dataset_id)
        return dataset.metadata if dataset else None

    def search_datasets(self, query: str, tags: Optional[List[str]] = None) -> List[CatalogEntry]:
        results = []
        query_lower = query.lower()

        for dataset in self.datasets.values():
            if not dataset.metadata.is_active:
                continue

            match = False

            if query_lower in dataset.name.lower() or \
               (dataset.description and query_lower in dataset.description.lower()):
                match = True

            if tags:
                tag_match = any(tag in dataset.metadata.tags for tag in tags)
                match = match and tag_match

            if match:
                entry = CatalogEntry(
                    dataset_id=dataset.id,
                    dataset_name=dataset.name,
                    description=dataset.description,
                    source_type=dataset.metadata.source_type,
                    tags=dataset.metadata.tags,
                    owner=dataset.metadata.owner,
                    last_updated=dataset.metadata.updated_at,
                    is_available=dataset.metadata.is_active
                )
                results.append(entry)

        return results


class FileCatalogProvider(InMemoryCatalogProvider):
    def __init__(self, catalog_file: str):
        self.catalog_file = Path(catalog_file)
        super().__init__()
        self._load_from_file()

    def _load_from_file(self):
        if self.catalog_file.exists():
            with open(self.catalog_file, 'r') as f:
                catalog_data = json.load(f)
                self._load_catalog(catalog_data)

    def refresh(self):
        self.datasets.clear()
        self._load_from_file()


class CatalogService:
    def __init__(self, provider: CatalogProvider):
        self.provider = provider

    def discover_datasets(self, tenant_id: Optional[str] = None) -> List[CatalogEntry]:
        return self.provider.list_datasets(tenant_id)

    def get_dataset_info(self, dataset_id: str) -> Optional[Dataset]:
        metadata = self.provider.get_dataset_metadata(dataset_id)
        if metadata:
            for dataset_id_key, dataset in getattr(self.provider, 'datasets', {}).items():
                if dataset_id_key == dataset_id:
                    return dataset
        return None

    def search(self, query: str, tags: Optional[List[str]] = None) -> List[CatalogEntry]:
        return self.provider.search_datasets(query, tags)

    def get_datasets_by_type(self, source_type: DataSourceType) -> List[CatalogEntry]:
        all_datasets = self.provider.list_datasets()
        return [d for d in all_datasets if d.source_type == source_type]