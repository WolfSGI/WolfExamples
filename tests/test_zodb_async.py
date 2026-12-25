from structlog.testing import capture_logs


EXAMPLE = ("zodb_async",)


def test_connection_is_opened_after_the_long_task(client, monkeypatch):
    from zodb_async import app

    durations = []

    def sleep(duration):
        # Nothing is opened yet.
        assert "ZODB connection opened." not in [
            log["event"] for log in logs]
        durations.append(duration)

    monkeypatch.setattr(app, "sleep", sleep)
    with capture_logs() as logs:
        client.get("/").mustcontain("Task done.")

    assert durations == [5]
    assert [
        log["event"] for log in logs if log["event"].startswith("ZODB")
    ] == ["ZODB connection opened.", "ZODB connection closed."]
