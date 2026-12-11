"""Console entry point for the ``cobalt`` command.

This module implements the console entry point for the ``cobalt`` command.
"""

import argparse

import uvicorn

from cobalt.routes.console import COMMANDS, queue_work


def serve(host: str, port: int, *, reload: bool) -> None:
    """Run the HTTP server with uvicorn.

    Args:
        host: Host to bind.
        port: Port to bind.
        reload: Whether to reload on file changes.
    """
    uvicorn.run(
        "cobalt.bootstrap.app:create_app",
        factory=True,
        host=host,
        port=port,
        reload=reload,
    )


def main() -> None:
    """Run the ``cobalt`` console application.

    The ``cobalt`` console application is run.
    """
    parser = argparse.ArgumentParser(prog="cobalt")
    subcommands = parser.add_subparsers(dest="command")

    serve_parser = subcommands.add_parser("serve", help="Run the HTTP server.")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", default=8000, type=int)
    serve_parser.add_argument("--reload", action="store_true")

    work_parser = subcommands.add_parser(
        "queue:work",
        help="Process queued jobs.",
    )
    work_parser.add_argument("--queue", default=None)
    work_parser.add_argument("--concurrency", default=None, type=int)
    work_parser.add_argument("--once", action="store_true")

    for name in COMMANDS:
        subcommands.add_parser(name)

    args = parser.parse_args()
    if args.command == "serve":
        serve(args.host, args.port, reload=args.reload)
    elif args.command == "queue:work":
        queue_work(
            queue=args.queue,
            concurrency=args.concurrency,
            once=args.once,
        )
    elif args.command in COMMANDS:
        COMMANDS[args.command]()
    else:
        parser.print_help()


if __name__ == "__main__":  # pragma: no cover
    main()
