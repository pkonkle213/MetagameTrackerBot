import logging

from custom_errors import KnownError
from services.object_storage_service import delete_file
from tuple_conversions import DataConverted

logger = logging.getLogger(__name__)


def DiscardStagedSourceFiles(data: DataConverted) -> None:
    """Delete uploaded source files for a review that will not be committed."""
    failures = []
    for file_path in data.staged_source_files:
        try:
            if not delete_file(file_path):
                raise RuntimeError("Object storage did not confirm file deletion")
        except Exception as error:
            logger.exception("Failed to delete staged source file %s", file_path)
            failures.append(error)

    if failures:
        raise KnownError(
            "Uploaded source files could not be cleaned up. "
            "No event results were saved."
        ) from failures[0]
