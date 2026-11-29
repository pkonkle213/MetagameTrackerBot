import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from services import object_storage_service


class ObjectStorageMetadataTests(unittest.TestCase):
    def setUp(self):
        self.metadata = {
            "discord_user_id": "1234",
            "discord_channel_id": "5678",
            "discord_guild_id": "9012",
        }
        self.blob = Mock()
        self.bucket = Mock()
        self.bucket.blob.return_value = self.blob
        self.client = SimpleNamespace(
            _Client__bucket=Mock(return_value=self.bucket)
        )
        self.client_patch = patch.object(
            object_storage_service, "get_client", return_value=self.client
        )
        self.client_patch.start()
        self.addCleanup(self.client_patch.stop)

    def test_upload_bytes_sets_discord_metadata_on_the_stored_object(self):
        path = object_storage_service.upload_bytes(
            b"csv data",
            "event/source.csv",
            metadata=self.metadata,
        )

        self.assertEqual(path, "/NewEventData/event/source.csv")
        self.assertEqual(self.blob.metadata, self.metadata)
        self.blob.upload_from_string.assert_called_once_with(
            b"csv data", content_type="application/octet-stream"
        )

    def test_upload_json_sets_metadata_and_json_content_type(self):
        object_storage_service.upload_json(
            {"rounds": []},
            "event/source.json",
            metadata=self.metadata,
        )

        self.assertEqual(self.blob.metadata, self.metadata)
        self.blob.upload_from_string.assert_called_once_with(
            '{\n  "rounds": []\n}', content_type="application/json"
        )

    def test_upload_string_sets_metadata_and_text_content_type(self):
        object_storage_service.upload_string(
            "event data",
            "event/source.txt",
            metadata=self.metadata,
        )

        self.assertEqual(self.blob.metadata, self.metadata)
        self.blob.upload_from_string.assert_called_once_with(
            "event data", content_type="text/plain"
        )

    def test_upload_file_sets_metadata(self):
        path = object_storage_service.upload_file(
            "/tmp/source.txt",
            "event/source.txt",
            metadata=self.metadata,
        )

        self.assertEqual(path, "/NewEventData/event/source.txt")
        self.assertEqual(self.blob.metadata, self.metadata)
        self.blob.upload_from_filename.assert_called_once_with("/tmp/source.txt")


if __name__ == "__main__":
    unittest.main()
