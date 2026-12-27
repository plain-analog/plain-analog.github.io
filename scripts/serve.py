"""Build and serve the PlainAnalog static site locally for preview."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_site import DEFAULT_OUT, build, write_output  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="Build and serve PlainAnalog site locally.")
    ap.add_argument("--port", type=int, default=8000, help="Local TCP port (default: 8000)")
    ap.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Build directory (default: dist/)")
    ap.add_argument("--incubating", action="store_true", help="Include incubating locales")
    args = ap.parse_args()

    result = build(incubating=args.incubating)
    out = args.out.resolve()
    write_output(result, out)
    print(f"Built {len(result)} files into {out}")
    print(f"Serving http://{args.host}:{args.port}/ (en/ and zh/) — press Ctrl+C to stop")

    handler = partial(SimpleHTTPRequestHandler, directory=str(out))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
