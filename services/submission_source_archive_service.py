import logging
from collections.abc import Callable
from typing import Any

from services.object_storage_service import upload_bytes, upload_json, upload_string

logger = logging.getLogger(__name__)

SourceUploader = Callable[[Any, str], str]


def _ArchiveSourceFile(
    data: Any,
    file_path: str,
    uploader: SourceUploader,
    source_type: str,
) -> tuple[str, ...]:
    try:
        uploader(data, file_path)
    except Exception:
        logger.exception("Unable to archive %s source data", source_type)
        return ()
    return (file_path,)


def ArchiveMeleeSourceFile(data: dict | list, file_path: str) -> tuple[str, ...]:
    """Archive Melee's source JSON and report successful uploads."""
    return _ArchiveSourceFile(data, file_path, upload_json, "Melee")


def ArchiveCSVSourceFile(data: bytes, file_path: str) -> tuple[str, ...]:
    """Archive a submitted CSV and report successful uploads."""
    return _ArchiveSourceFile(data, file_path, upload_bytes, "CSV")


def ArchiveManualSourceFile(data: str, file_path: str) -> tuple[str, ...]:
    """Archive manual submission text and report successful uploads."""
    return _ArchiveSourceFile(data, file_path, upload_string, "manual")
