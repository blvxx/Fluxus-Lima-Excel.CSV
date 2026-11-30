from __future__ import annotations

import sys
import threading
from types import SimpleNamespace

import pytest

from fluxus_lima import desktop


class FakeServer:
    server_port = 43127

    def __init__(self):
        self.stopped = threading.Event()
        self.closed = False
        self.shutdown_called = False

    def serve_forever(self):
        self.stopped.wait(timeout=5)

    def shutdown(self):
        self.shutdown_called = True
        self.stopped.set()

    def server_close(self):
        self.closed = True


def test_desktop_uses_the_local_server_and_starts_gui_on_main_thread(monkeypatch):
    server = FakeServer()
    captured = {}

    def create_window(title, *, url, **kwargs):
        captured["title"] = title
        captured["url"] = url
        captured["window_options"] = kwargs

    def start(**kwargs):
        captured["start_options"] = kwargs
        captured["start_thread"] = threading.current_thread()

    fake_webview = SimpleNamespace(create_window=create_window, start=start)
    monkeypatch.setattr(desktop, "create_server", lambda **_kwargs: server)
    monkeypatch.setitem(sys.modules, "webview", fake_webview)

    assert desktop.main([]) == 0

    assert captured["title"] == "Fluxus Lima"
    assert captured["url"] == "http://127.0.0.1:43127/"
    assert captured["window_options"]["width"] == 1280
    assert captured["window_options"]["height"] == 850
    assert captured["window_options"]["min_size"] == (900, 600)
    assert captured["start_options"] == {"debug": False, "private_mode": True}
    assert captured["start_thread"] is threading.main_thread()
    assert server.shutdown_called is True
    assert server.closed is True


def test_desktop_reports_optional_dependency_when_pywebview_is_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "webview", None)

    with pytest.raises(SystemExit, match=r'pip install "fluxus-lima\[desktop\]"'):
        desktop.main([])


def test_desktop_always_stops_the_local_server_when_window_start_fails(monkeypatch):
    server = FakeServer()
    fake_webview = SimpleNamespace(
        create_window=lambda *_args, **_kwargs: None,
        start=lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("window failed")),
    )
    monkeypatch.setattr(desktop, "create_server", lambda **_kwargs: server)
    monkeypatch.setitem(sys.modules, "webview", fake_webview)

    with pytest.raises(RuntimeError, match="window failed"):
        desktop.main([])

    assert server.shutdown_called is True
    assert server.closed is True
