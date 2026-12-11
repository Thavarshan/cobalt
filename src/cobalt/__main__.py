"""Console entry point for the ``cobalt`` command."""

import argparse

import uvicorn

from cobalt.routes.console import COMMANDS


def serve(host: str, port: int, *, reload: bool) -> None:
    """Run the HTTP server with uvicorn."""
    uvicorn.run(
        "cobalt.bootstrap.app:create_app",
        factory=True,
        host=host,
        port=port,
        reload=reload,
    )


def main() -> None:
    """Run the ``cobalt`` console application."""
    parser = argparse.ArgumentParser(prog="cobalt")
    subcommands = parser.add_subparsers(dest="command")

    serve_parser = subcommands.add_parser("serve", help="Run the HTTP server.")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", default=8000, type=int)
    serve_parser.add_argument("--reload", action="store_true")

    for name in COMMANDS:
        subcommands.add_parser(name)

    args = parser.parse_args()
    if args.command == "serve":
        serve(args.host, args.port, reload=args.reload)
    elif args.command in COMMANDS:
        COMMANDS[args.command]()
    else:
        parser.print_help()


if __name__ == "__main__":  # pragma: no cover
    main()
