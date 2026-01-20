"""Pinecone vector database client wrapper.

Provides initialization, upsert, query, and delete operations for Pinecone
indexes with support for index-specific hosts.

Port of: src/lib/pinecone.ts
"""

from typing import List, Dict, Any, Optional
from pinecone import Pinecone, ServerlessSpec

from ..config.settings import get_settings


class PineconeConfig:
    """Pinecone configuration."""

    def __init__(self, api_key: str, index_folders: str, index_files: str,
                 folders_host: str, files_host: str):
        self.api_key = api_key
        self.index_folders = index_folders
        self.index_files = index_files
        self.folders_host = folders_host
        self.files_host = files_host


class VectorRecord:
    """Represents a vector record for upsert."""

    def __init__(self, id: str, values: List[float], metadata: Dict[str, Any]):
        self.id = id
        self.values = values
        self.metadata = metadata


# Global state
_pinecone_client: Optional[Pinecone] = None
_config: Optional[PineconeConfig] = None


def init_pinecone(api_key: str, index_folders: str, index_files: str,
                  folders_host: str = None, files_host: str = None) -> None:
    """Initialize Pinecone client.

    Args:
        api_key: Pinecone API key
        index_folders: Name of the folders index
        index_files: Name of the files index
        folders_host: Host URL for folders index
        files_host: Host URL for files index

    Raises:
        ValueError: If already initialized
    """
    global _pinecone_client, _config

    if _pinecone_client is not None:
        print("Pinecone already initialized")
        return

    # Get hosts from settings if not provided
    settings = get_settings()
    folders_host = folders_host or settings.pinecone_folders_host
    files_host = files_host or settings.pinecone_files_host

    if not folders_host or not files_host:
        raise ValueError("Pinecone hosts must be provided for both indexes")

    _config = PineconeConfig(api_key, index_folders, index_files, folders_host, files_host)
    _pinecone_client = Pinecone(api_key=api_key)

    print("Pinecone initialized successfully")


def get_client() -> Pinecone:
    """Get Pinecone client instance.

    Returns:
        Pinecone client

    Raises:
        RuntimeError: If Pinecone not initialized
    """
    if _pinecone_client is None:
        raise RuntimeError("Pinecone not initialized. Call init_pinecone first.")
    return _pinecone_client


def get_index(index_name: str):
    """Get Pinecone index with correct host.

    Args:
        index_name: Name of the index

    Returns:
        Pinecone Index instance

    Raises:
        RuntimeError: If Pinecone not initialized
        ValueError: If index name is invalid or host not configured
    """
    if _config is None:
        raise RuntimeError("Pinecone not initialized")

    client = get_client()

    # Determine the correct host
    if index_name == _config.index_folders:
        host = _config.folders_host
    elif index_name == _config.index_files:
        host = _config.files_host
    else:
        raise ValueError(f"Unknown index name: {index_name}")

    if not host:
        raise ValueError(f"Missing Pinecone host for index: {index_name}")

    return client.Index(index_name, host=host)


async def upsert_vectors(
    index_name: str,
    vectors: List[Dict[str, Any]],
    namespace: Optional[str] = None
) -> None:
    """Upsert vectors to Pinecone index.

    Args:
        index_name: Name of the index
        vectors: List of vector records (dict with id, values, metadata)
        namespace: Optional namespace

    Raises:
        RuntimeError: If upsert fails
    """
    try:
        index = get_index(index_name)

        # Use namespace if provided
        index_ns = index.namespace(namespace) if namespace else index

        # Batch upsert in chunks of 100
        batch_size = 100
        for i in range(0, len(vectors), batch_size):
            batch = vectors[i:i + batch_size]
            index_ns.upsert(vectors=batch)

        print(f"Upserted {len(vectors)} vectors to index {index_name}")

    except Exception as e:
        print(f"Error upserting vectors to {index_name}: {e}")
        raise


async def query_index(
    index_name: str,
    query_vector: List[float],
    top_k: int = 10,
    filter_dict: Optional[Dict[str, Any]] = None,
    namespace: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Query Pinecone index.

    Args:
        index_name: Name of the index
        query_vector: Query vector
        top_k: Number of top results to return
        filter_dict: Optional metadata filter
        namespace: Optional namespace

    Returns:
        List of matches with id, score, and metadata

    Raises:
        RuntimeError: If query fails
    """
    try:
        index = get_index(index_name)

        # Use namespace if provided
        index_ns = index.namespace(namespace) if namespace else index

        # Query index
        query_response = index_ns.query(
            vector=query_vector,
            top_k=top_k,
            include_metadata=True,
            filter=filter_dict
        )

        # Extract matches
        matches = []
        for match in query_response.get("matches", []):
            matches.append({
                "id": match.get("id", ""),
                "score": match.get("score", 0.0),
                "metadata": match.get("metadata", {})
            })

        return matches

    except Exception as e:
        print(f"Error querying index {index_name}: {e}")
        raise


async def delete_vectors(
    index_name: str,
    ids: List[str],
    namespace: Optional[str] = None
) -> None:
    """Delete vectors from Pinecone index.

    Args:
        index_name: Name of the index
        ids: List of vector IDs to delete
        namespace: Optional namespace

    Raises:
        RuntimeError: If delete fails
    """
    try:
        index = get_index(index_name)

        # Use namespace if provided
        index_ns = index.namespace(namespace) if namespace else index

        # Delete vectors
        index_ns.delete(ids=ids)
        print(f"Deleted {len(ids)} vectors from index {index_name}")

    except Exception as e:
        print(f"Error deleting vectors from {index_name}: {e}")
        raise


def get_folder_index_name() -> str:
    """Get folder index name.

    Returns:
        Folder index name

    Raises:
        RuntimeError: If Pinecone not initialized
    """
    if _config is None:
        raise RuntimeError("Pinecone not initialized")
    return _config.index_folders


def get_file_index_name() -> str:
    """Get file index name.

    Returns:
        File index name

    Raises:
        RuntimeError: If Pinecone not initialized
    """
    if _config is None:
        raise RuntimeError("Pinecone not initialized")
    return _config.index_files


def is_initialized() -> bool:
    """Check if Pinecone is initialized.

    Returns:
        True if initialized, False otherwise
    """
    return _pinecone_client is not None and _config is not None
