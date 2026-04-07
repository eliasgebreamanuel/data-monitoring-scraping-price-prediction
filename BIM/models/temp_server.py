#!/usr/bin/env python3
"""Simple static file server for the models directory."""

from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Serve files from the BIM/models directory."
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Host interface to bind (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to listen on (default: 8000).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    models_dir = Path(__file__).resolve().parent

    handler = partial(SimpleHTTPRequestHandler, directory=str(models_dir))
    server = ThreadingHTTPServer((args.host, args.port), handler)

    print(f"Serving {models_dir} at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
