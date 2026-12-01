import re

import sources


class DriveFiles:
    tree = {
        "root": [
            {"id": "folder", "name": "Notes", "mimeType": "application/vnd.google-apps.folder", "modifiedTime": "2026-01-01T00:00:00Z"},
            {"id": "root-new", "name": "Root note", "mimeType": "text/plain", "modifiedTime": "2026-02-01T00:00:00Z"},
        ],
        "folder": [
            {"id": "nested-old", "name": "Old note", "mimeType": "text/plain", "modifiedTime": "2026-01-01T00:00:00Z"},
            {"id": "nested-new", "name": "New note", "mimeType": "text/plain", "modifiedTime": "2026-02-01T00:00:00Z"},
        ],
    }

    def list(self, **kwargs):
        parent = re.search(r"'([^']+)' in parents", kwargs["q"])
        return type("Request", (), {"execute": lambda _: {"files": self.tree[parent.group(1)]}})()


def test_drive_walks_nested_folders_and_filters_files_by_cursor() -> None:
    files = list(sources._drive_files(type("Service", (), {"files": lambda _: DriveFiles()})(), "root", "2026-01-15T00:00:00Z"))

    assert [file["id"] for file in files] == ["root-new", "nested-new"]
