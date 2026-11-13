import json
from replit.object_storage import Client

BUCKET_NAME = "NewEventData"


def get_client() -> Client:
    """Gets the Replit Object Storage client for the NewEventData bucket."""
    return Client()


def upload_bytes(data: bytes, destination_name: str, content_type: str = "application/octet-stream") -> str:
    """
    Uploads bytes data to the NewEventData bucket.
    
    Args:
        data: The bytes data to upload
        destination_name: Name for the file in storage
        content_type: MIME type of the content
    
    Returns:
        str: The path to the uploaded file in storage
    """
    client = get_client()
    client.upload_from_bytes(destination_name, data)
    
    return f"/{BUCKET_NAME}/{destination_name}"


def upload_string(content: str, destination_name: str, content_type: str = "text/plain") -> str:
    """
    Uploads string content to the NewEventData bucket.
    
    Args:
        content: The string content to upload
        destination_name: Name for the file in storage
        content_type: MIME type of the content
    
    Returns:
        str: The path to the uploaded file in storage
    """
    client = get_client()
    client.upload_from_text(destination_name, content)
    
    return f"/{BUCKET_NAME}/{destination_name}"


def upload_json(data: dict | list, destination_name: str) -> str:
    """
    Uploads a JSON object to the NewEventData bucket.
    
    Args:
        data: The dict or list to serialize and upload as JSON
        destination_name: Name for the file in storage (should end with .json)
    
    Returns:
        str: The path to the uploaded file in storage
    """
    client = get_client()
    json_content = json.dumps(data, indent=2)
    client.upload_from_text(destination_name, json_content)
    
    return f"/{BUCKET_NAME}/{destination_name}"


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
