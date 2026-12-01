import json
from types import SimpleNamespace

import db
import sources


def test_drive_returns_none_without_configuration(monkeypatch) -> None:
    monkeypatch.delenv("GOOGLE_OAUTH_CLIENT_FILE", raising=False)
    monkeypatch.delenv("GOOGLE_SERVICE_ACCOUNT_FILE", raising=False)
    assert sources._drive_credentials() is None


def test_drive_oauth_uses_saved_token(monkeypatch, tmp_path) -> None:
    token_file = tmp_path / "drive-token.json"
    token_file.write_text(json.dumps({
        "token": "access", "refresh_token": "refresh", "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": "client", "client_secret": "secret", "scopes": sources.DRIVE_SCOPES,
        "expiry": "2099-01-01T00:00:00Z",
    }))
    monkeypatch.setenv("GOOGLE_OAUTH_CLIENT_FILE", str(tmp_path / "client.json"))
    monkeypatch.setenv("GOOGLE_OAUTH_TOKEN_FILE", str(token_file))

    credentials = sources._drive_credentials()

    assert credentials.refresh_token == "refresh"
    assert credentials.scopes == sources.DRIVE_SCOPES


def test_drive_backfill_defaults_to_historical(monkeypatch) -> None:
    monkeypatch.setattr(sources.db, "latest", lambda source: None)
    monkeypatch.delenv("GOOGLE_DRIVE_BACKFILL_DAYS", raising=False)

    assert sources._drive_cursor() == sources.datetime(1970, 1, 1, tzinfo=sources.timezone.utc)


def test_drive_tree_backfills_once_for_an_existing_folder(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("DB_PATH", str(tmp_path / "brain.db"))
    monkeypatch.setenv("GOOGLE_DRIVE_FOLDER_ID", "folder-1")
    db.add("drive", "existing", "2026-11-20T00:00:00Z", "", "", "")

    assert sources._drive_cursor() == sources.datetime(1970, 1, 1, tzinfo=sources.timezone.utc)

    db.set_state("drive-tree:folder-1", "done")
    assert sources._drive_cursor() == sources.datetime(2026, 11, 20, tzinfo=sources.timezone.utc)
