"""Native desktop shell around the authenticated loopback assistant."""

from __future__ import annotations

import argparse
import sys
import threading

from . import __version__
from .webapp import create_server


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fluxus-lima-desktop",
        description="Open Fluxus Lima in a native desktop window.",
    )
    parser.add_argument("--port", type=int, default=0, help="Local port (default: choose an available port)")
    parser.add_argument("--width", type=int, default=1280, help="Initial window width")
    parser.add_argument("--height", type=int, default=860, help="Initial window height")
    parser.add_argument("--debug", action="store_true", help="Enable the webview developer tools")
    parser.add_argument("--version", action="version", version=f"Fluxus Lima {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Start the shared local HTTP service and host it in pywebview."""
    parser = _parser()
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    if not 800 <= args.width <= 3840:
        parser.error("--width must be between 800 and 3840")
    if not 600 <= args.height <= 2160:
        parser.error("--height must be between 600 and 2160")

    try:
        import webview
    except ImportError:
        print(
            "The desktop window needs pywebview. Install it with: "
            "python -m pip install 'fluxus-lima[desktop]'",
            file=sys.stderr,
        )
        return 2

    server = create_server(host="127.0.0.1", port=args.port)
    thread = threading.Thread(
        target=server.serve_forever,
        name="fluxus-lima-local-server",
        daemon=True,
    )
    address = f"http://127.0.0.1:{server.server_port}/"
    try:
        thread.start()
        print(f"Fluxus Lima desktop is running locally: {address}", flush=True)
        # The local page exports XLSX, JSON, profiles and corrected copies as blobs.
        previous_downloads = webview.settings["ALLOW_DOWNLOADS"]
        webview.settings["ALLOW_DOWNLOADS"] = True
        try:
            webview.create_window(
                "Fluxus Lima",
                address,
                width=args.width,
                height=args.height,
                min_size=(800, 600),
                resizable=True,
                confirm_close=True,
            )
            webview.start(debug=args.debug)
        finally:
            webview.settings["ALLOW_DOWNLOADS"] = previous_downloads
    except KeyboardInterrupt:
        return 130
    except Exception as exc:  # noqa: BLE001 - native webview backends raise platform-specific errors
        print(f"Could not start the native desktop window: {exc}", file=sys.stderr)
        print(
            "You can still use the local browser interface with 'fluxus-lima-app'.",
            file=sys.stderr,
        )
        return 2
    finally:
        if thread.is_alive():
            server.shutdown()
        server.server_close()
        if thread.is_alive():
            thread.join(timeout=5)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
