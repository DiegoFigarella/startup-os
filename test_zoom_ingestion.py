def test_zoom_summary_is_mirrored(monkeypatch, tmp_path) -> None:
    import sources

    monkeypatch.setenv("DB_PATH", str(tmp_path / "brain.db"))
    monkeypatch.setenv("ZOOM_ACCOUNT_ID", "account")
    monkeypatch.setenv("ZOOM_CLIENT_ID", "client")
    monkeypatch.setenv("ZOOM_CLIENT_SECRET", "secret")
    responses = iter((
        {"access_token": "token"},
        {"summaries": [{"meeting_uuid": "meeting-1", "meeting_start_time": "2026-11-24T12:00:00Z", "meeting_topic": "Weekly sync"}]},
        {"meeting_start_time": "2026-11-24T12:00:00Z", "meeting_host_email": "maya@example.com", "meeting_topic": "Weekly sync", "summary_overview": "Launch plan agreed.", "next_steps": ["Maya sends notes"], "summary_doc_url": "https://zoom.us/summary/1"},
    ))
    mirrored = []
    monkeypatch.setattr(sources, "_http_json", lambda *_args, **_kwargs: next(responses))
    monkeypatch.setattr(sources.company_brain_client, "ingest", lambda *args, **kwargs: mirrored.append((args, kwargs)))

    sources.zoom()

    args, kwargs = mirrored[0]
    assert args == ("zoom", "meeting-1", "2026-11-24T12:00:00Z", "maya@example.com", "Weekly sync", "Launch plan agreed.\nNext steps:\n- Maya sends notes", "https://zoom.us/summary/1")
    assert kwargs == {"revision": "2026-11-24T12:00:00Z"}
