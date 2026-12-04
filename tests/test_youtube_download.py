"""YouTube ingest: an intermittent format error must not fail the fetch."""

from __future__ import annotations

import pytest


def test_download_falls_back_to_another_configuration(tmp_path, monkeypatch):
    """YouTube served 'Requested format is not available' to one configuration
    while another worked minutes later; the app gave up after one attempt."""
    import src.data.youtube as yt

    calls = []

    class FakeYDL:
        def __init__(self, opts):
            self.opts = opts
            calls.append(opts.get("format"))

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def extract_info(self, url, download=True):
            if len(calls) == 1:
                raise RuntimeError("ERROR: Requested format is not available")
            (tmp_path / "abc123.mp4").write_bytes(b"x")
            return {"id": "abc123", "title": "t", "duration": 10}

        def prepare_filename(self, info):
            return str(tmp_path / "abc123.mp4")

    monkeypatch.setattr(yt.yt_dlp, "YoutubeDL", FakeYDL)
    monkeypatch.setattr(yt, "_ensure_ffmpeg", lambda: None)
    path, title, dur = yt.download_youtube_video("https://www.youtube.com/watch?v=abc123abc12",
                                                 output_dir=tmp_path, max_duration_s=60)
    assert len(calls) == 2 and path.exists() and dur == 10


def test_download_reports_the_error_when_every_configuration_fails(tmp_path, monkeypatch):
    import src.data.youtube as yt

    class AlwaysFails:
        def __init__(self, opts):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def extract_info(self, url, download=True):
            raise RuntimeError("HTTP Error 403: Forbidden")

    monkeypatch.setattr(yt.yt_dlp, "YoutubeDL", AlwaysFails)
    monkeypatch.setattr(yt, "_ensure_ffmpeg", lambda: None)
    with pytest.raises(RuntimeError, match="403"):
        yt.download_youtube_video("https://www.youtube.com/watch?v=abc123abc12", output_dir=tmp_path)
