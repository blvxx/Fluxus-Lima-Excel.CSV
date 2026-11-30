"""Native desktop wrapper around the existing loopback-only local assistant."""

from __future__ import annotations

import argparse
import threading
from typing import Any

from . import __version__
from .webapp import create_server


def main(argv: list[str] | None = None) -> int:
    """Open Fluxus Lima in a native window without changing the local server."""
    parser = argparse.ArgumentParser(
        prog="fluxus-lima-desktop",
        description="Open the local Fluxus Lima assistant in a native desktop window.",
    )
    parser.add_argument("--debug", action="store_true", help="Enable pywebview developer tools.")
    parser.add_argument("--version", action="version", version=f"Fluxus Lima {__version__}")
    args = parser.parse_args(argv)

    try:
        import webview
    except ImportError as exc:
        raise SystemExit(
            "The desktop runtime is not installed. Run: "
            'python -m pip install "fluxus-lima[desktop]"'
        ) from exc

    server = create_server(host="127.0.0.1", port=0)
    server_thread = threading.Thread(
        target=server.serve_forever,
        name="fluxus-lima-local-server",
        daemon=True,
    )
    address = f"http://127.0.0.1:{server.server_port}/"

    try:
        server_thread.start()
        webview.create_window(
            "Fluxus Lima",
            url=address,
            width=1280,
            height=850,
            min_size=(900, 600),
            resizable=True,
            text_select=True,
            confirm_close=False,
        )
        # The GUI loop must stay on the main thread (notably for macOS/Cocoa).
        webview.start(debug=args.debug, private_mode=True)
    finally:
        # serve_forever runs in its own thread, so shutdown is safe here.
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
