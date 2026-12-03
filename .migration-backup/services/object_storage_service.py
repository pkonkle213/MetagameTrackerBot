import os
import json
from collections.abc import Mapping
from replit.object_storage import Client

BUCKET_NAME = "NewEventData"
ObjectMetadata = Mapping[str, str]


def get_client() -> Client:
    """Gets the Replit Object Storage client for the NewEventData bucket."""
    return Client()


def _get_upload_blob(
    destination_name: str, metadata: ObjectMetadata | None = None
):
    """Get a GCS blob with optional App Storage custom metadata applied."""
    blob = get_client()._Client__bucket().blob(destination_name)
    if metadata is not None:
        blob.metadata = dict(metadata)
    return blob


def upload_file(
    file_path: str,
    destination_name: str | None = None,
    metadata: ObjectMetadata | None = None,
) -> str:
    """
    Uploads a file to the NewEventData bucket.
    
    Args:
        file_path: Path to the local file to upload
        destination_name: Name for the file in storage (optional, uses original name if not provided)
    
    Returns:
        str: The path to the uploaded file in storage
    """
    if destination_name is None:
        destination_name = os.path.basename(file_path)
    
    _get_upload_blob(destination_name, metadata).upload_from_filename(file_path)
    
    return f"/{BUCKET_NAME}/{destination_name}"


def upload_bytes(
    data: bytes,
    destination_name: str,
    content_type: str = "application/octet-stream",
    metadata: ObjectMetadata | None = None,
) -> str:
    """
    Uploads bytes data to the NewEventData bucket.
    
    Args:
        data: The bytes data to upload
        destination_name: Name for the file in storage
        content_type: MIME type of the content
    
    Returns:
        str: The path to the uploaded file in storage
    """
    _get_upload_blob(destination_name, metadata).upload_from_string(
        data, content_type=content_type
    )
    
    return f"/{BUCKET_NAME}/{destination_name}"


def upload_string(
    content: str,
    destination_name: str,
    content_type: str = "text/plain",
    metadata: ObjectMetadata | None = None,
) -> str:
    """
    Uploads string content to the NewEventData bucket.
    
    Args:
        content: The string content to upload
        destination_name: Name for the file in storage
        content_type: MIME type of the content
    
    Returns:
        str: The path to the uploaded file in storage
    """
    _get_upload_blob(destination_name, metadata).upload_from_string(
        content, content_type=content_type
    )
    
    return f"/{BUCKET_NAME}/{destination_name}"


def upload_json(
    data: dict | list,
    destination_name: str,
    metadata: ObjectMetadata | None = None,
) -> str:
    """
    Uploads a JSON object to the NewEventData bucket.
    
    Args:
        data: The dict or list to serialize and upload as JSON
        destination_name: Name for the file in storage (should end with .json)
    
    Returns:
        str: The path to the uploaded file in storage
    """
    json_content = json.dumps(data, indent=2)
    _get_upload_blob(destination_name, metadata).upload_from_string(
        json_content, content_type="application/json"
    )
    
    return f"/{BUCKET_NAME}/{destination_name}"


def download_file(source_name: str, destination_path: str) -> str:
    """
    Downloads a file from the NewEventData bucket.
    
    Args:
        source_name: Name of the file in storage
        destination_path: Local path to save the file
    
    Returns:
        str: The local path to the downloaded file
    """
    client = get_client()
    
    client.download_to_filename(source_name, destination_path)
    
    return destination_path


def download_as_bytes(source_name: str) -> bytes:
    """
    Downloads a file from the NewEventData bucket as bytes.
    
    Args:
        source_name: Name of the file in storage
    
    Returns:
        bytes: The file content as bytes
    """
    client = get_client()
    return client.download_as_bytes(source_name)


def download_as_string(source_name: str) -> str:
    """
    Downloads a file from the NewEventData bucket as a string.
    
    Args:
        source_name: Name of the file in storage
    
    Returns:
        str: The file content as string
    """
    client = get_client()
    return client.download_as_text(source_name)


def delete_file(file_name: str) -> bool:
    """
    Deletes a file from the NewEventData bucket.
    
    Args:
        file_name: Name of the file to delete
    
    Returns:
        bool: True if deletion was successful
    """
    client = get_client()
    client.delete(file_name)
    return True


def list_files(prefix: str | None = None) -> list:
    """
    Lists all files in the NewEventData bucket.
    
    Args:
        prefix: Optional prefix to filter files
    
    Returns:
        list: List of file names in the bucket
    """
    client = get_client()
    objects = client.list()
    
    if prefix:
        return [obj.name for obj in objects if obj.name.startswith(prefix)]
    return [obj.name for obj in objects]


def get_latest_file_bytes(prefix: str, allowed_suffix: str) -> tuple[str, bytes]:
    """Download the most recently updated matching object under a storage prefix."""
    client = get_client()
    # The App Storage SDK's public list() result includes names only. Its bucket
    # listing exposes GCS updated metadata, which is needed to identify the latest upload.
    bucket = client._Client__bucket()
    blobs = [
        blob
        for blob in bucket.list_blobs(prefix=prefix)
        if blob.name.lower().endswith(allowed_suffix.lower())
    ]
    if not blobs:
        raise FileNotFoundError(
            f"No {allowed_suffix} files found in the App Storage folder."
        )
    if any(blob.updated is None for blob in blobs):
        raise RuntimeError("App Storage did not return upload timestamps for all files.")

    latest = max(blobs, key=lambda blob: blob.updated)
    return latest.name, latest.download_as_bytes()


def get_object_updated(object_name: str):
    """Return the App Storage update timestamp for one object, if it exists."""
    blob = get_client()._Client__bucket().get_blob(object_name)
    return blob.updated if blob is not None else None


def file_exists(file_name: str) -> bool:
    """
    Checks if a file exists in the NewEventData bucket.
    
    Args:
        file_name: Name of the file to check
    
    Returns:
        bool: True if the file exists
    """
    client = get_client()
    return client.exists(file_name)
