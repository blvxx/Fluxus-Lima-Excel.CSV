from __future__ import annotations

import sys
import threading
from types import SimpleNamespace

from fluxus_lima import desktop


class FakeServer:
    server_port = 43127

    def __init__(self):
        self.shutdown_called = False
        self.close_called = False
        self.stop_event = threading.Event()

    def serve_forever(self):
        self.stop_event.wait(timeout=5)

    def shutdown(self):
        self.shutdown_called = True
        self.stop_event.set()

    def server_close(self):
        self.close_called = True


def test_desktop_starts_native_window_on_the_loopback_server(monkeypatch, capsys):
    server = FakeServer()
    calls = {}
    webview = SimpleNamespace(
        settings={"ALLOW_DOWNLOADS": False},
        create_window=lambda *args, **kwargs: calls.update(
            window_args=args,
            window_kwargs=kwargs,
        ),
        start=lambda **kwargs: calls.update(
            start_kwargs=kwargs, downloads=webview.settings["ALLOW_DOWNLOADS"]
        ),
    )
    monkeypatch.setitem(sys.modules, "webview", webview)
    monkeypatch.setattr(desktop, "create_server", lambda **kwargs: server)

    result = desktop.main(["--port", "43127", "--width", "1440", "--height", "900"])

    assert result == 0
    assert calls["window_args"] == ("Fluxus Lima", "http://127.0.0.1:43127/")
    assert calls["window_kwargs"]["width"] == 1440
    assert calls["window_kwargs"]["height"] == 900
    assert calls["window_kwargs"]["min_size"] == (800, 600)
    assert calls["start_kwargs"] == {"debug": False}
    assert calls["downloads"] is True
    assert webview.settings["ALLOW_DOWNLOADS"] is False
    assert server.shutdown_called is True
    assert server.close_called is True
    assert "running locally" in capsys.readouterr().out


def test_desktop_reports_optional_dependency_when_pywebview_is_missing(monkeypatch, capsys):
    monkeypatch.setitem(sys.modules, "webview", None)
    server_started = False

    def unexpected_server(**_kwargs):
        nonlocal server_started
        server_started = True
        raise AssertionError("Server must not start without the desktop dependency.")

    monkeypatch.setattr(desktop, "create_server", unexpected_server)

    assert desktop.main([]) == 2
    assert "fluxus-lima[desktop]" in capsys.readouterr().err
    assert server_started is False


def test_desktop_shuts_down_the_local_server_when_webview_fails(monkeypatch, capsys):
    server = FakeServer()
    webview = SimpleNamespace(
        settings={"ALLOW_DOWNLOADS": False},
        create_window=lambda *_args, **_kwargs: None,
        start=lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("renderer unavailable")),
    )
    monkeypatch.setitem(sys.modules, "webview", webview)
    monkeypatch.setattr(desktop, "create_server", lambda **_kwargs: server)

    assert desktop.main([]) == 2
    assert server.shutdown_called is True
    assert server.close_called is True
    assert webview.settings["ALLOW_DOWNLOADS"] is False
    assert "local browser interface" in capsys.readouterr().err


def test_desktop_rejects_unreasonable_window_dimensions():
    import pytest

    with pytest.raises(SystemExit) as error:
        desktop.main(["--width", "400"])
    assert error.value.code == 2
